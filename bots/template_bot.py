#!/usr/bin/env python3
"""Fast CodinGame Bot Programming starter template with turn-budget guard."""

import sys
import time

FIRST_TURN_BUDGET_S = 0.85   # safe margin for 1000ms turn 1
TURN_BUDGET_S = 0.040        # safe margin for 50ms per-turn games


def read_line() -> str:
    return sys.stdin.readline().strip()


def read_ints() -> list[int]:
    return list(map(int, sys.stdin.readline().split()))


def dbg(*args: object) -> None:
    """Visible in test-game logs; omitted in ranked battle logs."""
    print(*args, file=sys.stderr, flush=True)


def parse_init() -> dict:
    """Parse one-time initialization lines from stdin."""
    # Example:
    # my_id = int(read_line())
    return {}


def parse_turn(state: dict) -> dict:
    """Parse per-turn state from stdin."""
    return {}


def decide_action(state: dict, turn: dict, deadline: float) -> str:
    """Compute action before `deadline` (time.perf_counter())."""
    # Always maintain a valid fallback action first:
    best_action = "WAIT"

    # Iterative deepening / anytime search loop:
    # while time.perf_counter() < deadline:
    #     ...

    return best_action


def main() -> None:
    state = parse_init()
    turn_idx = 0

    while True:
        first_line = sys.stdin.readline()
        if not first_line:
            break

        start = time.perf_counter()
        budget = FIRST_TURN_BUDGET_S if turn_idx == 0 else TURN_BUDGET_S
        deadline = start + budget

        # If first_line is part of turn input, pass it into parse_turn
        turn = parse_turn(state)
        action = decide_action(state, turn, deadline)
        print(action, flush=True)
        turn_idx += 1


if __name__ == "__main__":
    main()
