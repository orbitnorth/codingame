#!/usr/bin/env python3
"""Fantastic Bits bot (distinct snaffle assignment, velocity lead, goal-clear throw)."""

import math
import sys


def main() -> None:
    my_team_id = int(sys.stdin.readline().strip())
    opp_goal_x = 16000 if my_team_id == 0 else 0
    my_goal_x = 0 if my_team_id == 0 else 16000

    while True:
        line = sys.stdin.readline()
        if not line:
            break
        _my_score, _my_magic = map(int, line.split())
        _opp_score, _opp_magic = map(int, sys.stdin.readline().split())
        entities = int(sys.stdin.readline().strip())

        my_wizards = []
        opp_wizards = []
        snaffles = []

        for _ in range(entities):
            parts = sys.stdin.readline().split()
            eid = int(parts[0])
            etype = parts[1]
            x, y, vx, vy, state = map(int, parts[2:7])
            if etype == "WIZARD":
                my_wizards.append((eid, x, y, vx, vy, state))
            elif etype == "OPPONENT_WIZARD":
                opp_wizards.append((eid, x, y, vx, vy, state))
            elif etype == "SNAFFLE":
                snaffles.append((eid, x, y, vx, vy, state))

        claimed_snaffles = set()
        for _, wx, wy, wvx, wvy, wstate in my_wizards:
            if wstate == 1:
                # Aim slightly away from nearest opponent wizard near the goal
                aim_y = 3750
                for _, ox, oy, _, _, _ in opp_wizards:
                    if abs(ox - opp_goal_x) < 3500 and abs(oy - 3750) < 1200:
                        aim_y = 2600 if oy >= 3750 else 4900
                        break
                print(f"THROW {opp_goal_x} {aim_y} 500", flush=True)
                continue

            # Pick closest available snaffle (preferring ones closer to our goal to defend)
            best_s = None
            best_cost = 10**12
            for sid, sx, sy, svx, svy, sstate in snaffles:
                if sid in claimed_snaffles and len(snaffles) > 1:
                    continue
                d = math.hypot(sx - wx, sy - wy)
                danger = 0.25 * abs(sx - my_goal_x)
                cost = d + danger + (1500 if sstate == 1 else 0)
                if cost < best_cost:
                    best_cost = cost
                    best_s = (sid, sx, sy, svx, svy)

            if best_s is not None:
                sid, sx, sy, svx, svy = best_s
                claimed_snaffles.add(sid)
                tx = max(0, min(16000, int(sx + svx - 0.4 * wvx)))
                ty = max(0, min(7500, int(sy + svy - 0.4 * wvy)))
                print(f"MOVE {tx} {ty} 150", flush=True)
            else:
                print(f"MOVE {my_goal_x} 3750 100", flush=True)


if __name__ == "__main__":
    main()
