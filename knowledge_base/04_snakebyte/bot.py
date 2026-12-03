#!/usr/bin/env python3
"""SnakeByte (Winter Challenge 2026) bot: BFS pathfinding to power sources with collision avoidance."""

import sys
from collections import deque

DIRS = [
    ("UP", 0, -1),
    ("DOWN", 0, 1),
    ("LEFT", -1, 0),
    ("RIGHT", 1, 0),
]


def parse_body(body_str: str) -> list[tuple[int, int]]:
    pts = []
    for seg in body_str.split(":"):
        x, y = seg.split(",")
        pts.append((int(x), int(y)))
    return pts


def main() -> None:
    _my_id = int(sys.stdin.readline().strip())
    width = int(sys.stdin.readline().strip())
    height = int(sys.stdin.readline().strip())
    grid = [sys.stdin.readline().rstrip("\r\n") for _ in range(height)]
    per_player = int(sys.stdin.readline().strip())
    my_ids = [int(sys.stdin.readline().strip()) for _ in range(per_player)]
    _opp_ids = [int(sys.stdin.readline().strip()) for _ in range(per_player)]
    my_id_set = set(my_ids)

    while True:
        line = sys.stdin.readline()
        if not line:
            break
        ps_count = int(line.strip())
        power_sources = set()
        for _ in range(ps_count):
            px, py = map(int, sys.stdin.readline().split())
            power_sources.add((px, py))

        snake_count = int(sys.stdin.readline().strip())
        snakes: dict[int, list[tuple[int, int]]] = {}
        occupied = set()
        for _ in range(snake_count):
            parts = sys.stdin.readline().split()
            sid = int(parts[0])
            body = parse_body(parts[1])
            snakes[sid] = body
            for pt in body[:-1]:
                occupied.add(pt)

        actions = []
        claimed_targets = set()

        for sid in my_ids:
            if sid not in snakes:
                continue
            body = snakes[sid]
            hx, hy = body[0]
            neck = body[1] if len(body) > 1 else None

            # BFS to nearest unclaimed power source
            q = deque([(hx, hy, None)])
            visited = {(hx, hy)}
            chosen_dir = None

            while q:
                cx, cy, first_dir = q.popleft()
                if (cx, cy) in power_sources and (cx, cy) not in claimed_targets and first_dir is not None:
                    chosen_dir = first_dir
                    claimed_targets.add((cx, cy))
                    break
                for dname, dx, dy in DIRS:
                    nx, ny = cx + dx, cy + dy
                    if nx < 0 or nx >= width or ny < 0 or ny >= height:
                        continue
                    if (nx, ny) == neck and cx == hx and cy == hy:
                        continue
                    if grid[ny][nx] == "#" or (nx, ny) in occupied or (nx, ny) in visited:
                        continue
                    visited.add((nx, ny))
                    q.append((nx, ny, dname if first_dir is None else first_dir))

            if chosen_dir is None:
                # Safe fallback move
                for dname, dx, dy in DIRS:
                    nx, ny = hx + dx, hy + dy
                    if 0 <= nx < width and 0 <= ny < height and (nx, ny) != neck:
                        if grid[ny][nx] != "#" and (nx, ny) not in occupied:
                            chosen_dir = dname
                            break

            if chosen_dir is not None:
                # Reserve next head cell to avoid friendly head-on collisions
                for dname, dx, dy in DIRS:
                    if dname == chosen_dir:
                        occupied.add((hx + dx, hy + dy))
                        break
                actions.append(f"{sid} {chosen_dir}")

        print(";".join(actions) if actions else "WAIT", flush=True)


if __name__ == "__main__":
    main()
