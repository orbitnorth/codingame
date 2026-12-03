#!/usr/bin/env python3
"""Spider Attack (Spring Challenge 2022) bot: threat-prioritized defense + patrol."""

import math
import sys


def main() -> None:
    base_x, base_y = map(int, sys.stdin.readline().split())
    heroes_per_player = int(sys.stdin.readline().strip())

    # Patrol anchors around base
    sign_x = 1 if base_x == 0 else -1
    sign_y = 1 if base_y == 0 else -1
    patrols = [
        (base_x + sign_x * 4800, base_y + sign_y * 1800),
        (base_x + sign_x * 2200, base_y + sign_y * 4600),
        (base_x + sign_x * 5200, base_y + sign_y * 4200),
    ]

    while True:
        line = sys.stdin.readline()
        if not line:
            break
        _my_hp, _my_mana = map(int, line.split())
        _opp_hp, _opp_mana = map(int, sys.stdin.readline().split())
        entity_count = int(sys.stdin.readline().strip())

        monsters = []
        for _ in range(entity_count):
            eid, etype, x, y, _sl, _ctrl, hp, vx, vy, near_base, threat_for = map(
                int, sys.stdin.readline().split()
            )
            if etype == 0:
                d_base = math.hypot(x - base_x, y - base_y)
                monsters.append((eid, x, y, hp, vx, vy, near_base, threat_for, d_base))

        # Sort monsters by danger to our base
        monsters.sort(
            key=lambda m: (
                0 if m[7] == 1 else (1 if m[7] == 0 else 2),
                0 if m[6] == 1 else 1,
                m[8],
            )
        )

        for i in range(heroes_per_player):
            if i < len(monsters) and (monsters[i][7] == 1 or monsters[i][8] < 8500):
                _, mx, my, _, mvx, mvy, _, _, _ = monsters[i]
                tx = max(0, min(17630, mx + mvx))
                ty = max(0, min(9000, my + mvy))
                print(f"MOVE {tx} {ty}", flush=True)
            else:
                px, py = patrols[i % len(patrols)]
                print(f"MOVE {px} {py}", flush=True)


if __name__ == "__main__":
    main()
