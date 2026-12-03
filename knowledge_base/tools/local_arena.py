#!/usr/bin/env python3
"""Single-bot stdin-fixture latency/crash benchmarker & Wilson CI A/B gate."""

from __future__ import annotations

import argparse
import math
import os
from pathlib import Path
import queue
import shlex
import subprocess
import sys
import threading
import time


def parse_cmd_tokens(cmd_parts: list[str]) -> list[str]:
    """Parse --cmd tokens Windows-safely without stripping backslashes."""
    if len(cmd_parts) > 1:
        return cmd_parts
    raw = cmd_parts[0]
    posix_mode = os.name != "nt"
    tokens = shlex.split(raw, posix=posix_mode)
    if not posix_mode:
        cleaned: list[str] = []
        for tok in tokens:
            if len(tok) >= 2 and tok[0] == tok[-1] and tok[0] in ('"', "'"):
                cleaned.append(tok[1:-1])
            else:
                cleaned.append(tok)
        return cleaned
    return tokens


def _reader_thread(pipe, out_q: queue.Queue[str | None]) -> None:
    try:
        for line in pipe:
            out_q.put(line)
    finally:
        out_q.put(None)


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    rank = (pct / 100.0) * (len(sorted_vals) - 1)
    lo = int(math.floor(rank))
    hi = int(math.ceil(rank))
    if lo == hi:
        return sorted_vals[lo]
    frac = rank - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def _drain_stderr(err_q: queue.Queue[str | None]) -> list[str]:
    lines: list[str] = []
    while True:
        try:
            item = err_q.get_nowait()
        except queue.Empty:
            break
        if item is not None:
            lines.append(item.rstrip("\r\n"))
    return lines


def run_bench_stream(args: argparse.Namespace, cmd_tokens: list[str], fixture_text: str) -> int:
    if args.turns is not None:
        wall_timeout_s = max(
            5.0,
            (args.first_turn_budget_ms + max(0, args.turns - 1) * args.budget_ms) / 1000.0 + 2.0,
        )
    else:
        wall_timeout_s = max(10.0, (args.first_turn_budget_ms + 200 * args.budget_ms) / 1000.0)

    try:
        proc = subprocess.Popen(
            cmd_tokens,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as exc:
        print(f"[FAIL] failed to start command {cmd_tokens!r}: {exc}")
        return 2
    t0 = time.perf_counter()
    try:
        stdout_text, stderr_text = proc.communicate(input=fixture_text, timeout=wall_timeout_s)
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout_text, stderr_text = proc.communicate()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        print(
            f"[FAIL] stream timeout after {elapsed_ms:.2f} ms (wall limit {wall_timeout_s * 1000.0:.0f} ms)"
        )
        if args.verbose and stderr_text:
            print("--- stderr ---")
            print(stderr_text.rstrip())
        return 1

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    out_lines = stdout_text.splitlines()
    errors: list[str] = []

    if proc.returncode != 0:
        errors.append(f"non-zero exit code {proc.returncode}")
    if not stdout_text.strip():
        errors.append("empty stdout")
    if args.turns is not None:
        expected_total = args.turns * args.expected_lines
        if len(out_lines) != expected_total:
            errors.append(f"expected {expected_total} stdout lines, got {len(out_lines)}")

    status = "PASS" if not errors else "FAIL"
    print(f"[{status}] mode=stream total_ms={elapsed_ms:.2f} exit_code={proc.returncode} lines={len(out_lines)}")
    if args.turns and args.turns > 0:
        print(f"       avg_ms_per_turn={elapsed_ms / args.turns:.2f}")
    if errors:
        print("       errors: " + "; ".join(errors))
    if args.verbose:
        if out_lines:
            print("--- stdout ---")
            print("\n".join(out_lines))
        if stderr_text.strip():
            print("--- stderr ---")
            print(stderr_text.rstrip())

    return 0 if not errors else 1


def run_bench_step(args: argparse.Namespace, cmd_tokens: list[str], fixture_text: str) -> int:
    raw_lines = fixture_text.splitlines(keepends=True)
    # Normalize trailing newline so every line sent ends with '\n'
    norm_lines = [ln if ln.endswith("\n") else f"{ln}\n" for ln in raw_lines]

    if args.init_lines < 0 or args.lines_per_turn <= 0 or args.expected_lines <= 0:
        print("[FAIL] --init-lines >= 0, --lines-per-turn > 0, and --expected-lines > 0 are required.")
        return 2

    if len(norm_lines) < args.init_lines:
        print(f"[FAIL] fixture has {len(norm_lines)} lines, fewer than --init-lines {args.init_lines}.")
        return 2

    init_chunk = norm_lines[: args.init_lines]
    turn_pool = norm_lines[args.init_lines :]
    available_turns = len(turn_pool) // args.lines_per_turn
    if args.turns is not None:
        num_turns = min(args.turns, available_turns)
        if args.turns > available_turns:
            print(
                f"[FAIL] requested --turns {args.turns}, but fixture only provides {available_turns} turns."
            )
            return 2
    else:
        num_turns = available_turns

    if num_turns <= 0:
        print("[FAIL] fixture has 0 turns after --init-lines.")
        return 2

    try:
        proc = subprocess.Popen(
            cmd_tokens,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
    except OSError as exc:
        print(f"[FAIL] failed to start command {cmd_tokens!r}: {exc}")
        return 2

    out_q: queue.Queue[str | None] = queue.Queue()
    err_q: queue.Queue[str | None] = queue.Queue()
    t_out = threading.Thread(target=_reader_thread, args=(proc.stdout, out_q), daemon=True)
    t_err = threading.Thread(target=_reader_thread, args=(proc.stderr, err_q), daemon=True)
    t_out.start()
    t_err.start()

    turn_latencies_ms: list[float] = []
    captured_out: list[str] = []
    errors: list[str] = []

    try:
        assert proc.stdin is not None
        if init_chunk:
            proc.stdin.writelines(init_chunk)
            proc.stdin.flush()

        for turn_idx in range(num_turns):
            budget_ms = args.first_turn_budget_ms if turn_idx == 0 else args.budget_ms
            budget_s = budget_ms / 1000.0
            start_idx = turn_idx * args.lines_per_turn
            chunk = turn_pool[start_idx : start_idx + args.lines_per_turn]

            t0 = time.perf_counter()
            deadline = t0 + budget_s
            try:
                proc.stdin.writelines(chunk)
                proc.stdin.flush()
            except OSError as exc:
                errors.append(f"turn {turn_idx + 1}: stdin write failed ({exc})")
                break

            turn_lines: list[str] = []
            timed_out = False
            eof_early = False

            for _ in range(args.expected_lines):
                remaining_s = deadline - time.perf_counter()
                if remaining_s <= 0:
                    timed_out = True
                    break
                try:
                    line = out_q.get(timeout=remaining_s)
                except queue.Empty:
                    timed_out = True
                    break
                if line is None:
                    eof_early = True
                    break
                turn_lines.append(line.rstrip("\r\n"))

            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            if timed_out:
                errors.append(
                    f"turn {turn_idx + 1}: timed out after {elapsed_ms:.2f} ms (limit {budget_ms:.2f} ms)"
                )
                break
            if eof_early:
                errors.append(f"turn {turn_idx + 1}: premature stdout EOF (received {len(turn_lines)}/{args.expected_lines} lines)")
                break

            turn_latencies_ms.append(elapsed_ms)
            captured_out.extend(turn_lines)
            if elapsed_ms > budget_ms:
                errors.append(
                    f"turn {turn_idx + 1}: latency {elapsed_ms:.2f} ms exceeded budget {budget_ms:.2f} ms"
                )

        try:
            proc.stdin.close()
        except OSError:
            pass

        if not errors:
            try:
                rc = proc.wait(timeout=2.0)
                if rc != 0:
                    errors.append(f"non-zero exit code {rc}")
            except subprocess.TimeoutExpired:
                errors.append("process did not exit on stdin EOF within 2000 ms")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        for pipe in (proc.stdin, proc.stdout, proc.stderr):
            if pipe is not None:
                try:
                    pipe.close()
                except OSError:
                    pass
        t_out.join(timeout=1.0)
        t_err.join(timeout=1.0)

    stderr_lines = _drain_stderr(err_q)
    status = "PASS" if not errors else "FAIL"
    print(f"[{status}] mode=step turns_completed={len(turn_latencies_ms)}/{num_turns} exit_code={proc.returncode}")

    if turn_latencies_ms:
        t1_ms = turn_latencies_ms[0]
        subsequent = sorted(turn_latencies_ms[1:]) if len(turn_latencies_ms) > 1 else sorted(turn_latencies_ms)
        print(
            f"       turn_1_ms={t1_ms:.2f} | "
            f"min={subsequent[0]:.2f}ms p50={_percentile(subsequent, 50):.2f}ms "
            f"p95={_percentile(subsequent, 95):.2f}ms max={subsequent[-1]:.2f}ms"
        )

    if errors:
        print("       errors: " + "; ".join(errors))

    if args.verbose:
        for i, val in enumerate(turn_latencies_ms, start=1):
            print(f"  turn {i}: {val:.2f} ms")
        if captured_out:
            print("--- stdout ---")
            print("\n".join(captured_out))
        if stderr_lines:
            print("--- stderr ---")
            print("\n".join(stderr_lines))

    return 0 if not errors else 1


def cmd_bench(args: argparse.Namespace) -> int:
    fixture_path = Path(args.input)
    if not fixture_path.is_file():
        print(f"[FAIL] input fixture not found: {fixture_path}")
        return 2

    cmd_tokens = parse_cmd_tokens(args.cmd)
    if not cmd_tokens:
        print("[FAIL] empty --cmd")
        return 2

    fixture_text = fixture_path.read_text(encoding="utf-8-sig")
    if args.mode == "stream":
        return run_bench_stream(args, cmd_tokens, fixture_text)
    return run_bench_step(args, cmd_tokens, fixture_text)


def wilson_ci(successes: float, total: int, z: float) -> tuple[float, float]:
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    margin = (z / denom) * math.sqrt((p * (1.0 - p)) / total + z2 / (4.0 * total * total))
    return max(0.0, center - margin), min(1.0, center + margin)


def cmd_stats(args: argparse.Namespace) -> int:
    w, l, d = args.wins, args.losses, args.draws
    if w < 0 or l < 0 or d < 0:
        print("[FAIL] wins, losses, and draws must be non-negative.")
        return 2
    n = w + l + d
    if n == 0:
        print("[FAIL] total games N = 0.")
        return 2
    if not (0.0 <= args.baseline <= 1.0):
        print("[FAIL] --baseline must be in [0.0, 1.0].")
        return 2
    if not (args.z > 0.0 and math.isfinite(args.z)):
        print("[FAIL] --z must be a finite positive number (> 0).")
        return 2

    winrate = w / n
    effective_wins = w + 0.5 * d
    score_rate = effective_wins / n
    lo, hi = wilson_ci(effective_wins, n, args.z)

    if lo > args.baseline:
        verdict = "SHIP"
        note = "lower CI bound exceeds baseline"
    elif hi < args.baseline:
        verdict = "REJECT"
        note = "upper CI bound is below baseline"
    else:
        verdict = "NEED_MORE_GAMES"
        note = "CI overlaps baseline; collect more matches before submitting"

    print(f"Games: N={n} (W={w}, D={d}, L={l})")
    print(f"Raw Winrate:  {winrate * 100.0:.2f}%")
    print(f"Score Rate:   {score_rate * 100.0:.2f}%  (with 0.5*D)")
    print(f"Wilson CI:    [{lo * 100.0:.2f}%, {hi * 100.0:.2f}%]  (z={args.z:.2f}, baseline={args.baseline * 100.0:.2f}%)")
    print(f"Verdict:      {verdict} ({note})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Single-bot stdin-fixture benchmarker and A/B Wilson CI calculator."
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_bench = sub.add_parser("bench", help="Benchmark a single bot against a stdin fixture.")
    p_bench.add_argument(
        "--cmd",
        nargs="+",
        required=True,
        help="Bot command (either quoted string or multiple tokens).",
    )
    p_bench.add_argument("--input", required=True, help="Path to stdin fixture file.")
    p_bench.add_argument(
        "--mode",
        choices=["stream", "step"],
        default="stream",
        help="stream: pipe entire input; step: interactive turn-by-turn timing (default: stream).",
    )
    p_bench.add_argument(
        "--init-lines",
        type=int,
        default=0,
        help="Initial lines sent before Turn 1 in step mode (default: 0).",
    )
    p_bench.add_argument(
        "--lines-per-turn",
        type=int,
        default=1,
        help="Input lines fed per turn in step mode (default: 1).",
    )
    p_bench.add_argument("--turns", type=int, default=None, help="Number of turns to run/verify.")
    p_bench.add_argument(
        "--budget-ms",
        type=float,
        default=50.0,
        help="Per-turn latency budget in ms for turns >= 2 (default: 50.0).",
    )
    p_bench.add_argument(
        "--first-turn-budget-ms",
        type=float,
        default=1000.0,
        help="Turn 1 latency budget in ms in step mode (default: 1000.0).",
    )
    p_bench.add_argument(
        "--expected-lines",
        type=int,
        default=1,
        help="Expected stdout lines per turn (default: 1).",
    )
    p_bench.add_argument("--verbose", action="store_true", help="Print per-turn timings, stdout, and stderr.")
    p_bench.set_defaults(func=cmd_bench)

    p_stats = sub.add_parser("stats", help="Compute Wilson score confidence interval for A/B test matches.")
    p_stats.add_argument("--wins", type=int, required=True, help="Number of wins.")
    p_stats.add_argument("--losses", type=int, required=True, help="Number of losses.")
    p_stats.add_argument("--draws", type=int, default=0, help="Number of draws (default: 0).")
    p_stats.add_argument(
        "--baseline",
        type=float,
        default=0.5,
        help="Target baseline score rate to beat (default: 0.5).",
    )
    p_stats.add_argument(
        "--z",
        type=float,
        default=1.96,
        help="Z-score for confidence interval (default: 1.96 for 95%% CI).",
    )
    p_stats.set_defaults(func=cmd_stats)

    return parser


_BENCH_FLAGS = frozenset({
    "-h",
    "--help",
    "--cmd",
    "--input",
    "--mode",
    "--init-lines",
    "--lines-per-turn",
    "--turns",
    "--budget-ms",
    "--first-turn-budget-ms",
    "--expected-lines",
    "--verbose",
})


def _normalize_bench_argv(raw_argv: list[str]) -> list[str]:
    """Allow unquoted flags like `-B` inside `--cmd python -B bot.py`."""
    if not raw_argv or raw_argv[0] != "bench" or "--cmd" not in raw_argv:
        return raw_argv
    idx = raw_argv.index("--cmd")
    end = idx + 1
    while end < len(raw_argv) and raw_argv[end] not in _BENCH_FLAGS:
        end += 1
    cmd_slice = raw_argv[idx + 1 : end]
    if len(cmd_slice) <= 1:
        return raw_argv
    # Combine unquoted tokens using subprocess.list2cmdline? No, pass as single quoted arg via sentinel or just join?
    # Better: quote any token containing spaces/quotes, or inject via a single joined string only if flags present.
    # Actually simplest: if any token starts with '-', join with subprocess.list2cmdline so Windows & POSIX shlex both parse cleanly!
    if any(tok.startswith("-") for tok in cmd_slice):
        joined = subprocess.list2cmdline(cmd_slice) if os.name == "nt" else shlex.join(cmd_slice)
        return raw_argv[: idx + 1] + [joined] + raw_argv[end:]
    return raw_argv


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    norm_argv = _normalize_bench_argv(raw_argv)
    parser = build_parser()
    args = parser.parse_args(norm_argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
