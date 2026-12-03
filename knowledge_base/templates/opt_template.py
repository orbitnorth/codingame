#!/usr/bin/env python3
"""Contest-ready CodinGame Optimization Challenge starter template (Python 3.10+).

Supports both Optimization Challenge formats in a single file:
- MODE = "one_shot"   : Read full problem instance once, emit full solution lines.
- MODE = "multi_turn" : Read initial state + per-turn state loop until EOF.

Features:
- Fast sys.stdin.readline input helpers
- DeadlineGuard with batched time.perf_counter() checks
- DEBUG-gated stderr logger
- emit_local_score() emitting `BENCH_SCORE: <score>` to stderr for opt_bench.py
- Fallback-first solve_one_shot() / decide_turn_action() and EOF-safe main()
"""

from __future__ import annotations

import os
import sys
import time

MODE = "one_shot"             # "one_shot" or "multi_turn"
TOTAL_BUDGET_S = 0.85         # safe margin for 1s one-shot (tune for 5s/10s limits)
FIRST_TURN_BUDGET_S = 0.85    # safe margin for 1000 ms Turn 1 in multi_turn mode
TURN_BUDGET_S = 0.040         # safe margin for 50 ms per-turn in multi_turn mode
DEBUG = False                 # keep False in CodinGame submits
LOCAL_BENCH = os.environ.get("CG_LOCAL_BENCH", "") == "1"


def read_line() -> str:
    """Read one stripped line from stdin (empty string on EOF)."""
    return sys.stdin.readline().strip()


def read_tokens() -> list[str]:
    """Read whitespace-split tokens from the next stdin line."""
    return sys.stdin.readline().split()


def read_ints() -> list[int]:
    """Read whitespace-separated integers from the next stdin line."""
    return list(map(int, sys.stdin.readline().split()))


def dbg(*args: object) -> None:
    """Log to stderr only when DEBUG is True."""
    if DEBUG:
        print(*args, file=sys.stderr, flush=True)


def emit_local_score(score: float | int, enabled: bool = False) -> None:
    """Emit `BENCH_SCORE: <score>` to stderr for local opt_bench.py evaluation."""
    if enabled or os.environ.get("CG_LOCAL_BENCH", "") == "1":
        print(f"BENCH_SCORE: {score}", file=sys.stderr, flush=True)


class DeadlineGuard:
    """Lightweight anytime budget guard with batched clock checks."""

    __slots__ = ("start", "deadline")

    def __init__(self, budget_s: float) -> None:
        self.start = time.perf_counter()
        self.deadline = self.start + budget_s

    def expired(self) -> bool:
        return time.perf_counter() >= self.deadline

    def check(self, iters: int, mask: int = 63) -> bool:
        """Return True if deadline is reached (polled every `mask + 1` iters)."""
        return (iters & mask) == 0 and time.perf_counter() >= self.deadline

    def elapsed_ms(self) -> float:
        return (time.perf_counter() - self.start) * 1000.0


def parse_init() -> dict:
    """Parse one-time problem initialization from stdin (EOF-safe).

    In `one_shot` mode, reads all available lines (empty list on empty stdin).
    In `multi_turn` mode, defaults to returning `{}` so Turn 1's first line
    is not accidentally consumed; replace with init reads if the game has any.
    """
    if MODE == "one_shot":
        raw_lines = [line.strip() for line in sys.stdin]
        return {"empty": len(raw_lines) == 0, "raw_lines": raw_lines}
    return {}


def parse_turn(state: dict, first_line: str) -> dict:
    """Parse one full turn starting from `first_line` (already read for EOF check).

    Always consume `first_line` here (never discard it) to avoid off-by-one
    input desync.
    """
    _ = state
    return {"raw_first_line": first_line.strip()}


def solve_one_shot(state: dict, guard: DeadlineGuard) -> list[str]:
    """Build a valid baseline solution first, then improve it until `guard` expires."""
    _ = state
    best_lines = ["WAIT"]
    best_score = 0.0

    iters = 0
    while not guard.check(iters):
        # Improve candidate solution (LAHC / Tabu / LNS / Chokudai) here.
        iters += 1
        if iters >= 1:
            break  # remove once real anytime optimization loop is implemented

    dbg(f"one_shot elapsed={guard.elapsed_ms():.2f}ms score={best_score}")
    emit_local_score(best_score, enabled=LOCAL_BENCH)
    return best_lines


def decide_turn_action(state: dict, turn: dict, guard: DeadlineGuard) -> str:
    """Compute the best legal action for one turn before `guard` expires."""
    _ = state
    _ = turn
    best_action = "WAIT"
    best_score = 0.0

    iters = 0
    while not guard.check(iters):
        # Perform anytime search / rollout / RHEA step here.
        iters += 1
        if iters >= 1:
            break  # remove once real anytime optimization loop is implemented

    emit_local_score(best_score, enabled=LOCAL_BENCH)
    return best_action


def main() -> None:
    if MODE == "one_shot":
        state = parse_init()
        guard = DeadlineGuard(TOTAL_BUDGET_S)
        lines = solve_one_shot(state, guard)
        if lines:
            sys.stdout.write("\n".join(lines) + "\n")
            sys.stdout.flush()
        return

    if MODE == "multi_turn":
        state = parse_init()
        turn_idx = 0
        while True:
            first_line = sys.stdin.readline()
            if not first_line:
                break

            budget = FIRST_TURN_BUDGET_S if turn_idx == 0 else TURN_BUDGET_S
            guard = DeadlineGuard(budget)

            turn = parse_turn(state, first_line)
            action = decide_turn_action(state, turn, guard)
            dbg(f"t={turn_idx} elapsed={guard.elapsed_ms():.2f}ms act={action}")

            print(action, flush=True)
            turn_idx += 1
        return

    raise ValueError(f"Unsupported MODE: {MODE!r}")


if __name__ == "__main__":
    main()
