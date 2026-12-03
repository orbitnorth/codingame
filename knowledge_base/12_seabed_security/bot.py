#!/usr/bin/env python3
"""Seabed Security (Fall Challenge 2023) bot: radar-guided scanning + surfacing."""

import math
import sys


def main() -> None:
    creature_count = int(sys.stdin.readline().strip())
    creature_type = {}
    for _ in range(creature_count):
        cid, _color, ctype = map(int, sys.stdin.readline().split())
        creature_type[cid] = ctype

    turn = 0
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        _my_score = int(line.strip())
        _foe_score = int(sys.stdin.readline().strip())

        my_scans = {int(sys.stdin.readline().strip()) for _ in range(int(sys.stdin.readline().strip()))}
        _foe_scans = [int(sys.stdin.readline().strip()) for _ in range(int(sys.stdin.readline().strip()))]

        my_drones = []
        for _ in range(int(sys.stdin.readline().strip())):
            did, dx, dy, em, bat = map(int, sys.stdin.readline().split())
            my_drones.append((did, dx, dy, em, bat))

        for _ in range(int(sys.stdin.readline().strip())):
            sys.stdin.readline()

        drone_scans: dict[int, set[int]] = {d[0]: set() for d in my_drones}
        all_pending_scans = set()
        for _ in range(int(sys.stdin.readline().strip())):
            did, cid = map(int, sys.stdin.readline().split())
            if did in drone_scans:
                drone_scans[did].add(cid)
                all_pending_scans.add(cid)

        visible_fish = []
        monsters = []
        for _ in range(int(sys.stdin.readline().strip())):
            cid, cx, cy, cvx, cvy = map(int, sys.stdin.readline().split())
            if creature_type.get(cid, 0) == -1:
                monsters.append((cx, cy, cvx, cvy))
            else:
                visible_fish.append((cid, cx, cy))

        blips: dict[int, list[tuple[int, str]]] = {d[0]: [] for d in my_drones}
        for _ in range(int(sys.stdin.readline().strip())):
            parts = sys.stdin.readline().split()
            did, cid, rdir = int(parts[0]), int(parts[1]), parts[2]
            if did in blips and creature_type.get(cid, 0) != -1:
                blips[did].append((cid, rdir))

        unscanned_total = [
            cid for cid, ct in creature_type.items()
            if ct != -1 and cid not in my_scans and cid not in all_pending_scans
        ]

        for did, dx, dy, _em, bat in my_drones:
            # Surface when carrying enough scans or when nothing left to scan
            if len(drone_scans[did]) >= 3 or (not unscanned_total and len(drone_scans[did]) > 0):
                print(f"MOVE {dx} 400 0", flush=True)
                continue

            tx, ty = dx, min(8500, dy + 800)
            target_vis = [
                (cid, cx, cy) for cid, cx, cy in visible_fish
                if cid not in my_scans and cid not in all_pending_scans
            ]
            if target_vis:
                _, tx, ty = min(target_vis, key=lambda f: math.hypot(f[1] - dx, f[2] - dy))
            else:
                cand_blips = [
                    (cid, rdir) for cid, rdir in blips[did]
                    if cid not in my_scans and cid not in all_pending_scans
                ]
                if cand_blips:
                    _cid, rdir = cand_blips[0]
                    tx = dx + (1200 if "R" in rdir else -1200)
                    ty = dy + (1200 if "B" in rdir else -1200)

            # Simple monster repulsion
            for mx, my, mvx, mvy in monsters:
                if math.hypot(mx + mvx - dx, my + mvy - dy) < 1600:
                    tx = dx + (dx - (mx + mvx))
                    ty = dy + (dy - (my + mvy))
                    break

            tx = max(0, min(9999, int(tx)))
            ty = max(0, min(9999, int(ty)))
            light = 1 if (bat >= 5 and dy > 2200 and turn % 2 == 0) else 0
            print(f"MOVE {tx} {ty} {light}", flush=True)

        turn += 1


if __name__ == "__main__":
    main()
