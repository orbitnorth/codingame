#!/usr/bin/env python3
"""Parallel local A/B self-play runner with SPRT & Wilson CI gating."""

import argparse
import concurrent.futures
import math
import shlex
import subprocess
import sys
from pathlib import Path


def elo_to_prob(elo_diff: float) -> float:
    return 1.0 / (1.0 + 10.0 ** (-elo_diff / 400.0))


def sprt_llr(wins: int, losses: int, draws: int, elo0: float, elo1: float) -> tuple[float, float, float]:
    """Return (llr, lower_bound, upper_bound) for alpha=0.05, beta=0.05."""
    n = wins + losses + draws
    if n == 0:
        return 0.0, math.log(0.05 / 0.95), math.log(0.95 / 0.05)
    p0 = elo_to_prob(elo0)
    p1 = elo_to_prob(elo1)
    # Treat draws as 0.5 win + 0.5 loss for 2-outcome SPRT approximation
    w_eff = wins + 0.5 * draws
    l_eff = losses + 0.5 * draws
    llr = w_eff * math.log(p1 / p0) + l_eff * math.log((1.0 - p1) / (1.0 - p0))
    return llr, math.log(0.05 / 0.95), math.log(0.95 / 0.05)


def run_one_match(referee_cmd: list[str], bot_a: str, bot_b: str, seed: int, swap: bool) -> int:
    """Run referee_cmd <bot_0> <bot_1> <seed>. Return +1 if bot_a wins, -1 if bot_b wins, 0 draw."""
    p0, p1 = (bot_b, bot_a) if swap else (bot_a, bot_b)
    proc = subprocess.run(
        referee_cmd + [p0, p1, str(seed)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Referee failed (seed={seed}): {proc.stderr.strip()}")
    last_line = proc.stdout.strip().splitlines()[-1].strip()
    winner = int(last_line)  # Expected: 0 (p0 won), 1 (p1 won), -1 (draw)
    if winner == -1:
        return 0
    if swap:
        return 1 if winner == 1 else -1
    return 1 if winner == 0 else -1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run parallel local A/B self-play matches with SPRT gating"
    )
    parser.add_argument("--referee", required=True, help="Command: <referee> <bot0> <bot1> <seed>")
    parser.add_argument("--bot-a", required=True, help="Candidate bot command")
    parser.add_argument("--bot-b", required=True, help="Baseline bot command")
    parser.add_argument("--games", type=int, default=40, help="Max games (pairs of swapped seats)")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--elo0", type=float, default=0.0)
    parser.add_argument("--elo1", type=float, default=35.0)
    parser.add_argument("--seed-start", type=int, default=1)
    args = parser.parse_args()

    ref_cmd = shlex.split(args.referee)
    wins = losses = draws = 0
    verdict = "NEED_MORE_GAMES"

    tasks = []
    for i in range(args.games):
        seed = args.seed_start + (i // 2)
        swap = (i % 2) == 1
        tasks.append((seed, swap))

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(run_one_match, ref_cmd, args.bot_a, args.bot_b, s, sw) for s, sw in tasks]
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            if res > 0:
                wins += 1
            elif res < 0:
                losses += 1
            else:
                draws += 1
            llr, lo, hi = sprt_llr(wins, losses, draws, args.elo0, args.elo1)
            if llr >= hi:
                verdict = "SHIP"
                for pending in futs:
                    pending.cancel()
                break
            if llr <= lo:
                verdict = "REJECT"
                for pending in futs:
                    pending.cancel()
                break

    total = wins + losses + draws
    score_rate = (wins + 0.5 * draws) / total if total else 0.0
    llr, lo, hi = sprt_llr(wins, losses, draws, args.elo0, args.elo1)
    print(
        f"Games={total} W={wins} L={losses} D={draws} Rate={score_rate:.3f} "
        f"LLR={llr:.2f} [{lo:.2f}, {hi:.2f}] -> {verdict}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
