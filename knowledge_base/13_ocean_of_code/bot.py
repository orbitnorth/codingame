#!/usr/bin/env python3
"""Ocean of Code bot: Bayesian opponent position tracking + flood-fill pathing + torpedo."""

import sys
from collections import deque

DIRS = {"N": (0, -1), "S": (0, 1), "W": (-1, 0), "E": (1, 0)}


def sector_of(x: int, y: int) -> int:
    return (y // 5) * 3 + (x // 5) + 1


def main() -> None:
    width, height, _my_id = map(int, sys.stdin.readline().split())
    grid = [sys.stdin.readline().rstrip("\r\n") for _ in range(height)]
    water = {(x, y) for y in range(height) for x in range(width) if grid[y][x] == "."}

    # Spawn near center on water
    sx, sy = min(water, key=lambda p: abs(p[0] - 7) + abs(p[1] - 7))
    print(f"{sx} {sy}", flush=True)

    visited = {(sx, sy)}
    opp_cands = set(water)

    while True:
        line = sys.stdin.readline()
        if not line:
            break
        x, y, _my_life, _opp_life, torp_cd, _sonar_cd, _sil_cd, _mine_cd = map(int, line.split())
        _sonar_res = sys.stdin.readline().strip()
        opp_orders = sys.stdin.readline().strip()

        # Update Bayesian opponent position set
        if opp_orders != "NA":
            for order in opp_orders.split("|"):
                parts = order.strip().split()
                if not parts:
                    continue
                if parts[0] == "MOVE" and len(parts) >= 2 and parts[1] in DIRS:
                    dx, dy = DIRS[parts[1]]
                    opp_cands = {(ox + dx, oy + dy) for (ox, oy) in opp_cands if (ox + dx, oy + dy) in water}
                elif parts[0] == "SURFACE" and len(parts) >= 2:
                    sec = int(parts[1])
                    opp_cands = {p for p in opp_cands if sector_of(p[0], p[1]) == sec}
                elif parts[0] == "TORPEDO" and len(parts) >= 3:
                    tx, ty = int(parts[1]), int(parts[2])
                    opp_cands = {p for p in opp_cands if abs(p[0] - tx) + abs(p[1] - ty) <= 4}
                elif parts[0] == "SILENCE":
                    new_cands = set(opp_cands)
                    for ox, oy in opp_cands:
                        for dx, dy in DIRS.values():
                            for step in range(1, 5):
                                np = (ox + dx * step, oy + dy * step)
                                if np not in water:
                                    break
                                new_cands.add(np)
                    opp_cands = new_cands
            if not opp_cands:
                opp_cands = set(water)

        # Flood-fill space score for each valid move
        best_dir = None
        best_area = -1
        for dname, (dx, dy) in DIRS.items():
            nx, ny = x + dx, y + dy
            if (nx, ny) not in water or (nx, ny) in visited:
                continue
            q = deque([(nx, ny)])
            seen = {(nx, ny)} | visited
            area = 0
            while q:
                cx, cy = q.popleft()
                area += 1
                for mdx, mdy in DIRS.values():
                    mx, my = cx + mdx, cy + mdy
                    if (mx, my) in water and (mx, my) not in seen:
                        seen.add((mx, my))
                        q.append((mx, my))
            if area > best_area:
                best_area = area
                best_dir = dname

        cmds = []
        if torp_cd == 0 and opp_cands:
            cx = round(sum(p[0] for p in opp_cands) / len(opp_cands))
            cy = round(sum(p[1] for p in opp_cands) / len(opp_cands))
            in_range = [
                p for p in opp_cands
                if 2 <= abs(p[0] - x) + abs(p[1] - y) <= 4
            ]
            if in_range and len(opp_cands) <= 25:
                tx, ty = min(in_range, key=lambda p: abs(p[0] - cx) + abs(p[1] - cy))
                cmds.append(f"TORPEDO {tx} {ty}")

        if best_dir is not None:
            dx, dy = DIRS[best_dir]
            visited.add((x + dx, y + dy))
            cmds.append(f"MOVE {best_dir} TORPEDO")
        else:
            visited = {(x, y)}
            cmds.append("SURFACE")

        print("|".join(cmds), flush=True)


if __name__ == "__main__":
    main()
