#!/usr/bin/env python3
"""Ghost in the Cell bot: production/cost-ratio expansion across factory graph."""

import sys


def main() -> None:
    factory_count = int(sys.stdin.readline().strip())
    link_count = int(sys.stdin.readline().strip())
    dist = [[999] * factory_count for _ in range(factory_count)]
    for i in range(factory_count):
        dist[i][i] = 0
    for _ in range(link_count):
        f1, f2, d = map(int, sys.stdin.readline().split())
        dist[f1][f2] = d
        dist[f2][f1] = d

    while True:
        line = sys.stdin.readline()
        if not line:
            break
        entity_count = int(line.strip())
        factories = []
        for _ in range(entity_count):
            parts = sys.stdin.readline().split()
            eid = int(parts[0])
            etype = parts[1]
            a1, a2, a3, _a4, _a5 = map(int, parts[2:7])
            if etype == "FACTORY":
                factories.append((eid, a1, a2, a3))

        my_facts = [f for f in factories if f[1] == 1]
        other_facts = [f for f in factories if f[1] != 1]

        actions = []
        if my_facts and other_facts:
            for fid, _, cyborgs, prod in my_facts:
                avail = cyborgs - 1
                if avail <= 1:
                    continue
                best_t = max(
                    other_facts,
                    key=lambda t: (t[3] + 0.4) / ((t[2] + 1) * (dist[fid][t[0]] + 1)),
                )
                tid, _, t_cyb, _ = best_t
                send = min(avail, t_cyb + 2)
                if send > 0:
                    actions.append(f"MOVE {fid} {tid} {send}")

        print(";".join(actions) if actions else "WAIT", flush=True)


if __name__ == "__main__":
    main()
