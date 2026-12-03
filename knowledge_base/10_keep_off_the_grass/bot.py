#!/usr/bin/env python3
"""Keep Off The Grass (Fall Challenge 2022) bot: frontier expansion + smart spawning."""

import sys

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def main() -> None:
    width, height = map(int, sys.stdin.readline().split())

    while True:
        line = sys.stdin.readline()
        if not line:
            break
        my_matter, _opp_matter = map(int, line.split())

        grid = []
        my_unit_tiles = []
        spawn_candidates = []
        targets = []

        for y in range(height):
            row = []
            for x in range(width):
                scrap, owner, units, recycler, can_build, can_spawn, in_range = map(
                    int, sys.stdin.readline().split()
                )
                row.append((scrap, owner, units, recycler, can_build, can_spawn, in_range))
                if owner == 1 and units > 0:
                    my_unit_tiles.append((x, y, units))
                if owner == 1 and can_spawn == 1:
                    spawn_candidates.append((x, y))
                if owner != 1 and scrap > 0:
                    targets.append((x, y, owner))
            grid.append(row)

        actions = []

        # 1. Spawn on frontier tiles (owned tiles adjacent to non-owned scrap tiles)
        if spawn_candidates and my_matter >= 10:
            frontier = []
            for sx, sy in spawn_candidates:
                adj_non_mine = sum(
                    1
                    for dx, dy in DIRS
                    if 0 <= sx + dx < width
                    and 0 <= sy + dy < height
                    and grid[sy + dy][sx + dx][0] > 0
                    and grid[sy + dy][sx + dx][1] != 1
                )
                if adj_non_mine > 0:
                    frontier.append((adj_non_mine, sx, sy))
            frontier.sort(reverse=True)
            if not frontier:
                frontier = [(0, sx, sy) for sx, sy in spawn_candidates]
            idx = 0
            while my_matter >= 10 and frontier:
                _, sx, sy = frontier[idx % len(frontier)]
                actions.append(f"SPAWN 1 {sx} {sy}")
                my_matter -= 10
                idx += 1

        # 2. Move units toward nearest non-owned scrap tile
        if targets:
            for ux, uy, count in my_unit_tiles:
                # Prefer adjacent non-owned tiles first
                adj = [
                    (ux + dx, uy + dy)
                    for dx, dy in DIRS
                    if 0 <= ux + dx < width
                    and 0 <= uy + dy < height
                    and grid[uy + dy][ux + dx][0] > 0
                    and grid[uy + dy][ux + dx][1] != 1
                ]
                if adj:
                    for u_i in range(count):
                        tx, ty = adj[u_i % len(adj)]
                        actions.append(f"MOVE 1 {ux} {uy} {tx} {ty}")
                else:
                    tx, ty, _ = min(targets, key=lambda t: abs(t[0] - ux) + abs(t[1] - uy))
                    actions.append(f"MOVE {count} {ux} {uy} {tx} {ty}")

        print(";".join(actions) if actions else "WAIT", flush=True)


if __name__ == "__main__":
    main()
