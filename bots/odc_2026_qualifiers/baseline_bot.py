#!/usr/bin/env python3
"""Simple greedy baseline bot for ODC Champions 2026 Qualifications."""

import sys


def main() -> None:
    n, m = map(int, sys.stdin.readline().split())
    for _ in range(m):
        sys.stdin.readline()

    while True:
        first = sys.stdin.readline()
        if not first:
            break
        valid = []
        my_u = [0] * n
        for i in range(n):
            line = first if i == 0 else sys.stdin.readline()
            mu, _mt, _ou, _ot, ca = map(int, line.split())
            my_u[i] = mu
            if ca == 1:
                valid.append(i)
        if not valid:
            valid = [0]
        for k in range(5):
            print(valid[k % len(valid)])
        print("NONE", flush=True)


if __name__ == "__main__":
    main()
