#!/usr/bin/env python3
"""Contest-ready CodinGame Bot Programming starter template (Python 3.10+).

Features:
- Fast sys.stdin.readline input helpers
- DeadlineGuard with batched time.perf_counter() checks
- DEBUG-gated stderr logger (never prints inside hot loops unless enabled)
- Optional MESSAGE telemetry formatter
- Fallback-first decide_action() and off-by-one-safe main() turn loop
"""

from __future__ import annotations

import sys
import time

FIRST_TURN_BUDGET_S = 0.85   # safe margin for 1000 ms Turn 1
TURN_BUDGET_S = 0.040        # safe margin for 50 ms per-turn games
DEBUG = False                # keep False in ranked submits or log once per turn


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
    """Log to stderr only when DEBUG is True (stripped in ranked battles)."""
    if DEBUG:
        print(*args, file=sys.stderr, flush=True)


def format_action(action: str, msg: str | None = None) -> str:
    """Attach optional MESSAGE / debug tag to an action string."""
    if msg:
        return f"{action} {msg}"
    return action


class DeadlineGuard:
    """Lightweight anytime turn-budget guard with batched clock checks."""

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
    """Parse one-time initialization lines before the turn loop.

    Replace this body with the game's initialization reads, e.g.:
        width, height = read_ints()
        my_id = int(read_line())
        return {"width": width, "height": height, "my_id": my_id}
    """
    return {}


def parse_turn(state: dict, first_line: str) -> dict:
    """Parse one full turn starting from `first_line` (already read for EOF check).

    Always consume `first_line` here (never discard it) to avoid off-by-one
    input desync, e.g.:
        entity_count = int(first_line.strip())
        entities = [read_tokens() for _ in range(entity_count)]
        return {"entities": entities}
    """
    _ = state
    return {"raw_first_line": first_line.strip()}


def decide_action(state: dict, turn: dict, guard: DeadlineGuard) -> str:
    """Compute the best valid action before `guard` expires.

    Always construct a safe, legal fallback action *before* running search.
    """
    _ = state
    _ = turn
    best_action = "WAIT"

    # Example anytime search loop:
    # iters = 0
    # while not guard.check(iters):
    #     ...
    #     iters += 1
    # if guard.expired():
    #     return best_action
    _ = guard

    return best_action


def main() -> None:
    state = parse_init()
    turn_idx = 0

    while True:
        first_line = sys.stdin.readline()
        if not first_line:
            break

        budget = FIRST_TURN_BUDGET_S if turn_idx == 0 else TURN_BUDGET_S
        guard = DeadlineGuard(budget)

        turn = parse_turn(state, first_line)
        action = decide_action(state, turn, guard)
        dbg(f"t={turn_idx} elapsed={guard.elapsed_ms():.2f}ms act={action}")

        print(action, flush=True)
        turn_idx += 1


if __name__ == "__main__":
    main()
