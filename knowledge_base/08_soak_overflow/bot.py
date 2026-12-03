#!/usr/bin/env python3
"""Soak Overflow (Summer Challenge 2025) bot: optimal-range positioning + shoot/bomb/hunker."""

import sys


def main() -> None:
    my_id = int(sys.stdin.readline().strip())
    agent_data_count = int(sys.stdin.readline().strip())
    agent_meta = {}
    for _ in range(agent_data_count):
        aid, player, shoot_cd, opt_range, power, bombs = map(int, sys.stdin.readline().split())
        agent_meta[aid] = (player, shoot_cd, opt_range, power, bombs)

    width, height = map(int, sys.stdin.readline().split())
    grid = [[0] * width for _ in range(height)]
    for _ in range(height):
        vals = list(map(int, sys.stdin.readline().split()))
        for idx in range(0, len(vals), 3):
            gx, gy, ttype = vals[idx], vals[idx + 1], vals[idx + 2]
            grid[gy][gx] = ttype

    while True:
        line = sys.stdin.readline()
        if not line:
            break
        agent_count = int(line.strip())
        my_agents = []
        opp_agents = []
        for _ in range(agent_count):
            aid, x, y, cd, bombs, wetness = map(int, sys.stdin.readline().split())
            player = agent_meta[aid][0]
            if player == my_id:
                my_agents.append((aid, x, y, cd, bombs, wetness))
            else:
                opp_agents.append((aid, x, y, cd, bombs, wetness))

        _my_agent_count = int(sys.stdin.readline().strip())

        for idx, (aid, ax, ay, cd, bombs, _wet) in enumerate(my_agents):
            cmds = []
            if not opp_agents:
                # Wood 4 tutorial objective: move agents to (6,1) and (6,3)
                tx, ty = (6, 1) if idx == 0 else (6, 3)
                print(f"{aid};MOVE {tx} {ty}", flush=True)
                continue

            opt_range = agent_meta[aid][2]
            nearest_opp = min(opp_agents, key=lambda o: abs(o[1] - ax) + abs(o[2] - ay))
            oid, ox, oy, _, _, _ = nearest_opp
            dist = abs(ox - ax) + abs(oy - ay)

            # Move toward optimal shooting range if too far
            if dist > opt_range:
                best_step = None
                best_d = dist
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = ax + dx, ay + dy
                    if 0 <= nx < width and 0 <= ny < height and grid[ny][nx] == 0:
                        nd = abs(ox - nx) + abs(oy - ny)
                        if nd < best_d:
                            best_d = nd
                            best_step = (nx, ny)
                if best_step is not None:
                    cmds.append(f"MOVE {best_step[0]} {best_step[1]}")

            # Combat action: throw bomb if in range 4, else shoot if ready, else hunker
            if bombs > 0 and 2 <= dist <= 4:
                cmds.append(f"THROW {ox} {oy}")
            elif cd == 0 and dist <= opt_range * 2:
                cmds.append(f"SHOOT {oid}")
            else:
                cmds.append("HUNKER_DOWN")

            print(f"{aid};" + ";".join(cmds), flush=True)


if __name__ == "__main__":
    main()
