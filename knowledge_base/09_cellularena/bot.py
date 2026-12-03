#!/usr/bin/env python3
"""Cellularena (Winter Challenge 2024) bot: BFS expansion toward proteins and open space."""

import sys

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def main() -> None:
    width, height = map(int, sys.stdin.readline().split())

    while True:
        line = sys.stdin.readline()
        if not line:
            break
        entity_count = int(line.strip())

        my_organs = []
        blocked = set()
        proteins = {}

        for _ in range(entity_count):
            parts = sys.stdin.readline().split()
            x, y = int(parts[0]), int(parts[1])
            etype = parts[2]
            owner = int(parts[3])
            organ_id = int(parts[4])

            if etype in ("WALL",) or owner in (0, 1):
                blocked.add((x, y))
            if owner == 1:
                my_organs.append((organ_id, x, y))
            elif etype in ("A", "B", "C", "D"):
                proteins[(x, y)] = etype

        my_a, _my_b, _my_c, _my_d = map(int, sys.stdin.readline().split())
        _opp_stocks = sys.stdin.readline()
        req_count = int(sys.stdin.readline().strip())

        claimed = set()
        for _ in range(req_count):
            if my_a < 1:
                print("WAIT", flush=True)
                continue

            best_move = None
            best_score = -10**9
            for oid, ox, oy in my_organs:
                for dx, dy in DIRS:
                    nx, ny = ox + dx, oy + dy
                    if not (0 <= nx < width and 0 <= ny < height):
                        continue
                    if (nx, ny) in blocked or (nx, ny) in claimed:
                        continue
                    # Prefer protein sources (especially A), then open cells with many free neighbors
                    free_nbs = sum(
                        1
                        for ndx, ndy in DIRS
                        if 0 <= nx + ndx < width
                        and 0 <= ny + ndy < height
                        and (nx + ndx, ny + ndy) not in blocked
                    )
                    p_bonus = 20 if proteins.get((nx, ny)) == "A" else (10 if (nx, ny) in proteins else 0)
                    score = p_bonus + free_nbs
                    if score > best_score:
                        best_score = score
                        best_move = (oid, nx, ny)

            if best_move is not None:
                oid, nx, ny = best_move
                claimed.add((nx, ny))
                my_a -= 1
                print(f"GROW {oid} {nx} {ny} BASIC", flush=True)
            else:
                print("WAIT", flush=True)


if __name__ == "__main__":
    main()
