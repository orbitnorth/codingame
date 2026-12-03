#!/usr/bin/env python3
"""Multi-case local benchmarker and regression gate for CodinGame Optimization Challenges."""

from __future__ import annotations

import argparse
import glob
import json
import math
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
from typing import Any

DEFAULT_SCORE_PATTERN = r"^(?:BENCH_SCORE|LOCAL_SCORE|SCORE):\s*([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)$"
_LAST_NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")

_OPT_FLAGS = frozenset({
    "-h",
    "--help",
    "--cmd",
    "--cases",
    "--score-regex",
    "--score-source",
    "--fallback-last-number",
    "--objective",
    "--timeout-ms",
    "--baseline-json",
    "--save-json",
    "--verbose",
})


def parse_cmd_tokens(cmd_parts: list[str]) -> list[str]:
    """Parse --cmd tokens Windows-safely without stripping backslashes."""
    if not cmd_parts:
        return []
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


def _normalize_argv(raw_argv: list[str]) -> list[str]:
    """Allow unquoted flags like `-B` inside `--cmd python -B solver.py`."""
    if "--cmd" not in raw_argv:
        return raw_argv
    idx = raw_argv.index("--cmd")
    end = idx + 1
    while end < len(raw_argv) and raw_argv[end] not in _OPT_FLAGS:
        end += 1
    cmd_slice = raw_argv[idx + 1 : end]
    if len(cmd_slice) <= 1:
        return raw_argv
    if any(tok.startswith("-") for tok in cmd_slice):
        joined = subprocess.list2cmdline(cmd_slice) if os.name == "nt" else shlex.join(cmd_slice)
        return raw_argv[: idx + 1] + [joined] + raw_argv[end:]
    return raw_argv


def resolve_cases(patterns: list[str]) -> list[Path]:
    """Resolve directories, globs, and explicit files into a deduplicated sorted list."""
    resolved: list[Path] = []
    seen: set[Path] = set()

    for item in patterns:
        p = Path(item)
        candidates: list[Path] = []
        if p.is_dir():
            candidates = sorted(f for f in p.iterdir() if f.is_file())
        elif glob.has_magic(item):
            candidates = sorted(Path(m) for m in glob.glob(item) if Path(m).is_file())
        elif p.is_file():
            candidates = [p]

        for c in candidates:
            key = c.resolve()
            if key not in seen:
                seen.add(key)
                resolved.append(c)

    return resolved


def _extract_score_from_text(text: str, pattern: re.Pattern[str]) -> float | None:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    matches = list(pattern.finditer(normalized))
    if not matches:
        return None
    m = matches[-1]
    raw_val = m.group(1) if m.lastindex and m.lastindex >= 1 else m.group(0)
    try:
        val = float(raw_val.strip())
    except ValueError:
        return None
    return val if math.isfinite(val) else None


def parse_score(
    stdout_text: str,
    stderr_text: str,
    pattern: re.Pattern[str],
    score_source: str,
    fallback_last_number: bool,
) -> float | None:
    """Strictly parse a numeric score according to --score-source and fallback policy."""
    if score_source == "stderr":
        score = _extract_score_from_text(stderr_text, pattern)
    elif score_source == "stdout":
        score = _extract_score_from_text(stdout_text, pattern)
    else:  # "both"
        score = _extract_score_from_text(stderr_text, pattern)
        if score is None:
            score = _extract_score_from_text(stdout_text, pattern)

    if score is not None:
        return score

    if fallback_last_number:
        nums = _LAST_NUMBER_RE.findall(stdout_text)
        if nums:
            try:
                val = float(nums[-1])
                return val if math.isfinite(val) else None
            except ValueError:
                return None

    return None


def _classify_diff(
    curr_status: str,
    curr_score: float | None,
    base_entry: dict[str, Any] | None,
    objective: str,
) -> str:
    if curr_status != "PASS" or curr_score is None:
        return "BROKEN"
    if base_entry is None:
        return "NEW"
    if base_entry.get("status") != "PASS" or base_entry.get("score") is None:
        return "IMPROVED"
    base_score = float(base_entry["score"])
    if abs(curr_score - base_score) <= 1e-12:
        return "TIE"
    if objective == "maximize":
        return "IMPROVED" if curr_score > base_score else "REGRESSED"
    return "IMPROVED" if curr_score < base_score else "REGRESSED"


def run_benchmark(args: argparse.Namespace) -> int:
    if args.timeout_ms <= 0 or not math.isfinite(args.timeout_ms):
        print("[FAIL] --timeout-ms must be a finite positive number.", file=sys.stderr)
        return 2

    cmd_tokens = parse_cmd_tokens(args.cmd)
    if not cmd_tokens:
        print("[FAIL] empty --cmd.", file=sys.stderr)
        return 2

    try:
        regex_text = args.score_regex if args.score_regex is not None else DEFAULT_SCORE_PATTERN
        score_pattern = re.compile(regex_text, re.MULTILINE)
    except re.error as exc:
        print(f"[FAIL] invalid --score-regex: {exc}", file=sys.stderr)
        return 2

    case_paths = resolve_cases(args.cases)
    if not case_paths:
        print(f"[FAIL] no case files matched --cases {args.cases!r}.", file=sys.stderr)
        return 2

    baseline_data: dict[str, Any] | None = None
    if args.baseline_json:
        base_path = Path(args.baseline_json)
        if not base_path.is_file():
            print(f"[FAIL] baseline JSON not found: {base_path}", file=sys.stderr)
            return 2
        try:
            baseline_data = json.loads(base_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"[FAIL] failed to read baseline JSON {base_path}: {exc}", file=sys.stderr)
            return 2
        base_obj = baseline_data.get("objective")
        if base_obj is not None and base_obj != args.objective:
            print(
                f"[FAIL] objective mismatch: baseline={base_obj!r}, current={args.objective!r}.",
                file=sys.stderr,
            )
            return 2

    names = [p.name for p in case_paths]
    use_basename = len(set(names)) == len(names)
    case_keys = [p.name if use_basename else p.as_posix() for p in case_paths]

    timeout_s = args.timeout_ms / 1000.0
    case_results: dict[str, dict[str, Any]] = {}
    passed = 0
    total_wall_ms = 0.0
    max_wall_ms = 0.0
    scores: list[float] = []
    worst_case: tuple[str, float] | None = None
    best_case: tuple[str, float] | None = None

    for key, case_path in zip(case_keys, case_paths):
        case_input = case_path.read_text(encoding="utf-8-sig")
        t0 = time.perf_counter()
        status = "PASS"
        score: float | None = None
        err_detail = ""
        stdout_text = ""
        stderr_text = ""

        try:
            proc = subprocess.run(
                cmd_tokens,
                input=case_input,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_s,
            )
            wall_ms = (time.perf_counter() - t0) * 1000.0
            stdout_text = proc.stdout or ""
            stderr_text = proc.stderr or ""
            if proc.returncode != 0:
                status = "CRASH"
                err_detail = f"exit={proc.returncode}"
            elif not stdout_text.strip():
                status = "EMPTY_STDOUT"
                err_detail = "empty stdout"
            else:
                score = parse_score(
                    stdout_text,
                    stderr_text,
                    score_pattern,
                    args.score_source,
                    args.fallback_last_number,
                )
                if score is None:
                    status = "MISSING_SCORE"
                    err_detail = f"no score matched in {args.score_source}"
        except subprocess.TimeoutExpired:
            wall_ms = (time.perf_counter() - t0) * 1000.0
            status = "TIMEOUT"
            err_detail = f">{args.timeout_ms:.0f}ms"
        except OSError as exc:
            print(f"[FAIL] failed to start command {cmd_tokens!r}: {exc}", file=sys.stderr)
            return 2

        total_wall_ms += wall_ms
        if wall_ms > max_wall_ms:
            max_wall_ms = wall_ms

        entry: dict[str, Any] = {
            "status": status,
            "score": score,
            "wall_ms": round(wall_ms, 3),
        }
        if err_detail:
            entry["detail"] = err_detail

        if status == "PASS" and score is not None:
            passed += 1
            scores.append(score)
            if best_case is None or (
                score > best_case[1] if args.objective == "maximize" else score < best_case[1]
            ):
                best_case = (key, score)
            if worst_case is None or (
                score < worst_case[1] if args.objective == "maximize" else score > worst_case[1]
            ):
                worst_case = (key, score)

        diff_tag = ""
        if baseline_data is not None:
            base_cases = baseline_data.get("cases", {})
            base_entry = base_cases.get(key)
            label = _classify_diff(status, score, base_entry, args.objective)
            entry["diff"] = label
            if base_entry and base_entry.get("score") is not None and score is not None:
                delta = score - float(base_entry["score"])
                diff_tag = f" diff={label} ({delta:+.4g})"
            else:
                diff_tag = f" diff={label}"

        case_results[key] = entry

        if args.verbose or status != "PASS" or baseline_data is not None:
            score_str = f"{score:.6g}" if score is not None else "N/A"
            detail_str = f" ({err_detail})" if err_detail else ""
            print(f"[{status}] {key}: score={score_str} wall={wall_ms:.2f}ms{detail_str}{diff_tag}")

    total = len(case_paths)
    completion_rate = passed / total
    total_score = sum(scores) if scores else 0.0
    mean_score = (total_score / len(scores)) if scores else 0.0

    print(
        f"Summary: passed={passed}/{total} ({completion_rate * 100.0:.1f}%) "
        f"| objective={args.objective} "
        f"| total_score={total_score:.6g} mean_score={mean_score:.6g} "
        f"| wall_total={total_wall_ms:.2f}ms wall_max={max_wall_ms:.2f}ms"
    )
    if best_case is not None and worst_case is not None:
        print(
            f"         best={best_case[0]} ({best_case[1]:.6g}) "
            f"| worst={worst_case[0]} ({worst_case[1]:.6g})"
        )

    if args.save_json:
        report = {
            "objective": args.objective,
            "total_cases": total,
            "passed_cases": passed,
            "completion_rate": completion_rate,
            "total_score": total_score,
            "mean_score": mean_score,
            "total_wall_ms": round(total_wall_ms, 3),
            "max_wall_ms": round(max_wall_ms, 3),
            "cases": case_results,
        }
        save_path = Path(args.save_json)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    return 0 if passed == total else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Multi-case Optimization Challenge local benchmarker and baseline comparator."
    )
    parser.add_argument(
        "--cmd",
        nargs="+",
        required=True,
        help="Solver command (quoted string or tokens).",
    )
    parser.add_argument(
        "--cases",
        nargs="+",
        required=True,
        help="Case directories, glob patterns, or file paths.",
    )
    parser.add_argument(
        "--score-regex",
        default=None,
        help="Custom regex with group 1 capturing the numeric score.",
    )
    parser.add_argument(
        "--score-source",
        choices=["stderr", "stdout", "both"],
        default="stderr",
        help="Where to search for score lines (default: stderr).",
    )
    parser.add_argument(
        "--fallback-last-number",
        action="store_true",
        help="Opt-in fallback: parse the last numeric token in stdout if score regex did not match.",
    )
    parser.add_argument(
        "--objective",
        choices=["maximize", "minimize"],
        default="maximize",
        help="Score optimization direction (default: maximize).",
    )
    parser.add_argument(
        "--timeout-ms",
        type=float,
        default=5000.0,
        help="Per-case wall-clock timeout in milliseconds (default: 5000.0).",
    )
    parser.add_argument(
        "--baseline-json",
        default=None,
        help="Optional baseline JSON report from --save-json for per-case diffing.",
    )
    parser.add_argument(
        "--save-json",
        default=None,
        help="Optional path to save JSON benchmark summary.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print per-case results for passing cases as well.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    norm_argv = _normalize_argv(raw_argv)
    parser = build_parser()
    args = parser.parse_args(norm_argv)
    return run_benchmark(args)


if __name__ == "__main__":
    sys.exit(main())
