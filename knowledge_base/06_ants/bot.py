#!/usr/bin/env python3
"""Spring Challenge 2023 (Ants) bot: BFS distance from bases + egg/crystal priority."""

import sys
from collections import deque


def main() -> None:
    n_cells = int(sys.stdin.readline().strip())
    cell_type = [0] * n_cells
    neighbors = [[] for _ in range(n_cells)]

    for i in range(n_cells):
        vals = list(map(int, sys.stdin.readline().split()))
        cell_type[i] = vals[0]
        neighbors[i] = [nb for nb in vals[2:8] if nb != -1]

    _n_bases = int(sys.stdin.readline().strip())
    my_bases = list(map(int, sys.stdin.readline().split()))
    _opp_bases = list(map(int, sys.stdin.readline().split()))

    # Precompute BFS distance and nearest base for every cell
    dist = [-1] * n_cells
    nearest_base = [my_bases[0]] * n_cells
    q = deque()
    for b in my_bases:
        dist[b] = 0
        nearest_base[b] = b
        q.append(b)
    while q:
        u = q.popleft()
        for v in neighbors[u]:
            if dist[v] == -1:
                dist[v] = dist[u] + 1
                nearest_base[v] = nearest_base[u]
                q.append(v)

    turn = 0
    while True:
        first = sys.stdin.readline()
        if not first:
            break
        resources = [0] * n_cells
        my_ants = [0] * n_cells
        for i in range(n_cells):
            line = first if i == 0 else sys.stdin.readline()
            r, ma, _oa = map(int, line.split())
            resources[i] = r
            my_ants[i] = ma

        total_my_ants = sum(my_ants)
        targets = []
        for i in range(n_cells):
            if resources[i] <= 0 or dist[i] == -1:
                continue
            # Early game: boost eggs (type 1) to grow colony; otherwise focus crystals (type 2)
            weight = 2.2 if (cell_type[i] == 1 and turn < 20 and total_my_ants < 45) else 1.0
            score = weight * min(resources[i], 40) / (dist[i] + 1)
            targets.append((score, i))

        targets.sort(reverse=True)
        max_lines = max(2, min(6, total_my_ants // 6 + 1))
        cmds = []
        for _, tidx in targets[:max_lines]:
            strength = 2 if cell_type[tidx] == 1 else 1
            cmds.append(f"LINE {nearest_base[tidx]} {tidx} {strength}")

        print(";".join(cmds) if cmds else "WAIT", flush=True)
        turn += 1


if __name__ == "__main__":
    main()
