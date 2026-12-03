#!/usr/bin/env python3
"""Tron Battle bot: Voronoi territory + flood-fill reachable area (2-4 players)."""

import sys
from collections import deque

W, H = 30, 20
DIRS = (("UP", 0, -1), ("DOWN", 0, 1), ("LEFT", -1, 0), ("RIGHT", 1, 0))


def evaluate_move(
    sx: int,
    sy: int,
    opp_heads: list[tuple[int, int]],
    blocked: set[tuple[int, int]],
) -> tuple[int, int, int]:
    """Return (voronoi_territory, reachable_area, free_degree)."""
    dist_me = {(sx, sy): 1}
    q = deque([(sx, sy)])
    while q:
        cx, cy = q.popleft()
        d = dist_me[(cx, cy)] + 1
        for _, dx, dy in DIRS:
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in blocked and (nx, ny) not in dist_me:
                dist_me[(nx, ny)] = d
                q.append((nx, ny))

    dist_opp: dict[tuple[int, int], int] = {}
    oq = deque()
    for ox, oy in opp_heads:
        dist_opp[(ox, oy)] = 0
        oq.append((ox, oy))
    while oq:
        cx, cy = oq.popleft()
        d = dist_opp[(cx, cy)] + 1
        for _, dx, dy in DIRS:
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in blocked and (nx, ny) not in dist_opp:
                dist_opp[(nx, ny)] = d
                oq.append((nx, ny))

    voronoi = sum(
        1 for cell, d in dist_me.items()
        if d < dist_opp.get(cell, 9999)
    )
    free_deg = sum(
        1 for _, dx, dy in DIRS
        if 0 <= sx + dx < W and 0 <= sy + dy < H and (sx + dx, sy + dy) not in blocked
    )
    return (voronoi, len(dist_me), free_deg)


def main() -> None:
    trails: dict[int, set[tuple[int, int]]] = {}

    while True:
        line = sys.stdin.readline()
        if not line:
            break
        n, p = map(int, line.split())
        mx, my = 0, 0
        opp_heads = []
        for i in range(n):
            x0, y0, x1, y1 = map(int, sys.stdin.readline().split())
            if x0 == -1:
                trails.pop(i, None)
                continue
            if i not in trails:
                trails[i] = {(x0, y0)}
            trails[i].add((x1, y1))
            if i == p:
                mx, my = x1, y1
            else:
                opp_heads.append((x1, y1))

        blocked = set()
        for pts in trails.values():
            blocked |= pts

        best_dir = "LEFT"
        best_score = (-1, -1, -1)
        for dname, dx, dy in DIRS:
            nx, ny = mx + dx, my + dy
            if not (0 <= nx < W and 0 <= ny < H) or (nx, ny) in blocked:
                continue
            score = evaluate_move(nx, ny, opp_heads, blocked)
            if score > best_score:
                best_score = score
                best_dir = dname

        print(best_dir, flush=True)


if __name__ == "__main__":
    main()
