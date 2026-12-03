#!/usr/bin/env python3
"""Coders of the Caribbean bot (greedy rum-value/distance + target splitting)."""

import math
import sys


def hex_dist(x1: int, y1: int, x2: int, y2: int) -> float:
    return math.hypot(x1 - x2, y1 - y2)


def main() -> None:
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        my_ship_count = int(line.strip())
        entity_count = int(sys.stdin.readline().strip())

        my_ships = []
        opp_ships = []
        barrels = []

        for _ in range(entity_count):
            parts = sys.stdin.readline().split()
            eid = int(parts[0])
            etype = parts[1]
            x, y = int(parts[2]), int(parts[3])
            a1, a2, a3, a4 = int(parts[4]), int(parts[5]), int(parts[6]), int(parts[7])
            if etype == "SHIP":
                ship = (eid, x, y, a1, a2, a3)
                if a4 == 1:
                    my_ships.append(ship)
                else:
                    opp_ships.append(ship)
            elif etype == "BARREL":
                barrels.append((eid, x, y, a1))

        claimed = set()
        for _, sx, sy, _, _, _ in my_ships:
            best_target = None
            best_score = -1.0
            for bid, bx, by, rum in barrels:
                if bid in claimed and len(barrels) > len(my_ships):
                    continue
                d = hex_dist(sx, sy, bx, by)
                score = (rum + 10.0) / (d + 1.0)
                if score > best_score:
                    best_score = score
                    best_target = (bid, bx, by)

            if best_target is not None:
                claimed.add(best_target[0])
                print(f"MOVE {best_target[1]} {best_target[2]}", flush=True)
            elif opp_ships:
                _, ox, oy, _, _, _ = opp_ships[0]
                print(f"MOVE {ox} {oy}", flush=True)
            else:
                print("WAIT", flush=True)


if __name__ == "__main__":
    main()
