#!/usr/bin/env python3
"""Code4Life bot: greedy health/cost sample selection + molecule/lab state machine."""

import sys

MOLS = ("A", "B", "C", "D", "E")


def main() -> None:
    proj_count = int(sys.stdin.readline().strip())
    for _ in range(proj_count):
        sys.stdin.readline()

    while True:
        line = sys.stdin.readline()
        if not line:
            break
        p0 = line.split()
        target = p0[0]
        eta = int(p0[1])
        storage = list(map(int, p0[3:8]))
        expertise = list(map(int, p0[8:13]))
        _opp = sys.stdin.readline()
        available = list(map(int, sys.stdin.readline().split()))

        sample_count = int(sys.stdin.readline().strip())
        my_samples = []
        cloud_samples = []
        for _ in range(sample_count):
            parts = sys.stdin.readline().split()
            sid = int(parts[0])
            carried_by = int(parts[1])
            health = int(parts[4])
            costs = list(map(int, parts[5:10]))
            sample = (sid, health, costs)
            if carried_by == 0:
                my_samples.append(sample)
            elif carried_by == -1:
                cloud_samples.append(sample)

        if eta > 0:
            print("WAIT", flush=True)
            continue

        # 1. Check if we carry a sample ready to produce at LABORATORY
        ready = None
        for sid, health, costs in my_samples:
            needed = [max(0, costs[i] - expertise[i] - storage[i]) for i in range(5)]
            if sum(needed) == 0:
                ready = sid
                break

        if ready is not None:
            if target == "LABORATORY":
                print(f"CONNECT {ready}", flush=True)
            else:
                print("GOTO LABORATORY", flush=True)
            continue

        # 2. If carrying a sample, fetch needed molecules
        if my_samples:
            sid, health, costs = my_samples[0]
            needed = [max(0, costs[i] - expertise[i] - storage[i]) for i in range(5)]
            if sum(storage) < 10:
                for i in range(5):
                    if needed[i] > 0 and available[i] > 0:
                        if target == "MOLECULES":
                            print(f"CONNECT {MOLS[i]}", flush=True)
                        else:
                            print("GOTO MOLECULES", flush=True)
                        break
                else:
                    print("WAIT", flush=True)
                continue

        # 3. Pick best cloud sample from DIAGNOSIS
        if cloud_samples and len(my_samples) < 3:
            best = max(
                cloud_samples,
                key=lambda s: s[1] / max(1, sum(max(0, s[2][i] - expertise[i]) for i in range(5))),
            )
            if target == "DIAGNOSIS":
                print(f"CONNECT {best[0]}", flush=True)
            else:
                print("GOTO DIAGNOSIS", flush=True)
            continue

        print("WAIT", flush=True)


if __name__ == "__main__":
    main()
