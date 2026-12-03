#!/usr/bin/env python3
"""Exact local simulator & referee for ODC Champions 2026 Qualifications."""

import random
import subprocess
import sys
from dataclasses import dataclass, field


@dataclass
class GameState:
    n: int
    adj: list[list[int]]
    my_units: list[int]
    my_tol: list[int]
    opp_units: list[int]
    opp_tol: list[int]
    turn: int = 0

    def clone(self) -> "GameState":
        return GameState(
            n=self.n,
            adj=self.adj,
            my_units=self.my_units[:],
            my_tol=self.my_tol[:],
            opp_units=self.opp_units[:],
            opp_tol=self.opp_tol[:],
            turn=self.turn,
        )

    def controller(self, p: int) -> int:
        """1 = me, -1 = opp, 0 = neutral."""
        if self.my_units[p] > self.opp_units[p]:
            return 1
        if self.opp_units[p] > self.my_units[p]:
            return -1
        return 0

    def can_assign_for(self, p: int, player: int) -> bool:
        if player == 1:
            if self.my_tol[p] <= 0:
                return False
            if self.my_units[p] > 0:
                return True
            return any(self.controller(nb) == 1 for nb in self.adj[p])
        else:
            if self.opp_tol[p] <= 0:
                return False
            if self.opp_units[p] > 0:
                return True
            return any(self.controller(nb) == -1 for nb in self.adj[p])

    def step(
        self,
        my_assigns: list[int],
        my_spread: int | None,
        opp_assigns: list[int],
        opp_spread: int | None,
    ) -> None:
        # 1. Both players affect units (snapshot valid targets before applying)
        my_valid = [self.can_assign_for(p, 1) for p in range(self.n)]
        opp_valid = [self.can_assign_for(p, -1) for p in range(self.n)]

        my_touched = set()
        for p in my_assigns[:5]:
            if 0 <= p < self.n and my_valid[p]:
                self.my_units[p] += 1
                my_touched.add(p)
        for p in my_touched:
            self.my_tol[p] = max(0, self.my_tol[p] - 1)

        opp_touched = set()
        for p in opp_assigns[:5]:
            if 0 <= p < self.n and opp_valid[p]:
                self.opp_units[p] += 1
                opp_touched.add(p)
        for p in opp_touched:
            self.opp_tol[p] = max(0, self.opp_tol[p] - 1)

        # 2. Unit spread occurs
        my_do_spread = my_spread is not None and 0 <= my_spread < self.n and self.my_units[my_spread] >= 5
        opp_do_spread = opp_spread is not None and 0 <= opp_spread < self.n and self.opp_units[opp_spread] >= 5

        if my_do_spread:
            self.my_units[my_spread] -= 5
            for nb in self.adj[my_spread]:
                self.my_units[nb] += 1
        if opp_do_spread:
            self.opp_units[opp_spread] -= 5
            for nb in self.adj[opp_spread]:
                self.opp_units[nb] += 1

        # 3. Neighbor attrition
        ctrls = [self.controller(p) for p in range(self.n)]
        my_loss = [0] * self.n
        opp_loss = [0] * self.n
        for p in range(self.n):
            my_nbrs = sum(1 for nb in self.adj[p] if ctrls[nb] == 1)
            opp_nbrs = sum(1 for nb in self.adj[p] if ctrls[nb] == -1)
            if opp_nbrs > my_nbrs and self.my_units[p] > 0:
                my_loss[p] = 1
            if my_nbrs > opp_nbrs and self.opp_units[p] > 0:
                opp_loss[p] = 1
        for p in range(self.n):
            self.my_units[p] -= my_loss[p]
            self.opp_units[p] -= opp_loss[p]

        self.turn += 1

    def score_diff(self) -> int:
        my_c = sum(1 for p in range(self.n) if self.my_units[p] > self.opp_units[p])
        opp_c = sum(1 for p in range(self.n) if self.opp_units[p] > self.my_units[p])
        return my_c - opp_c


def generate_symmetric_graph(seed: int) -> tuple[int, list[tuple[int, int]], GameState]:
    rng = random.Random(seed)
    half = rng.randint(10, 28)
    n = half * 2
    edges_set: set[tuple[int, int]] = set()

    def add_edge(u: int, v: int) -> None:
        if u != v:
            a, b = (u, v) if u < v else (v, u)
            edges_set.add((a, b))

    # Connected backbone on first half, mirrored to second half
    for i in range(half - 1):
        j = rng.randint(0, i)
        add_edge(i, j)
        add_edge(n - 1 - i, n - 1 - j)

    # Extra symmetric edges + cross-links
    extra = rng.randint(half, min(90, half * 3))
    for _ in range(extra):
        u = rng.randrange(n)
        v = rng.randrange(n)
        add_edge(u, v)
        add_edge(n - 1 - u, n - 1 - v)

    adj: list[list[int]] = [[] for _ in range(n)]
    edges = sorted(edges_set)
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)

    my_u = [0] * n
    opp_u = [0] * n
    my_t = [5] * n
    opp_t = [5] * n
    my_u[0] = 5
    my_t[0] = 4
    opp_u[n - 1] = 5
    opp_t[n - 1] = 4

    return n, edges, GameState(n=n, adj=adj, my_units=my_u, my_tol=my_t, opp_units=opp_u, opp_tol=opp_t)


def run_referee(cmd0: str, cmd1: str, seed: int) -> int:
    n, edges, state = generate_symmetric_graph(seed)
    p0 = subprocess.Popen(cmd0, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    p1 = subprocess.Popen(cmd1, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        init_str = f"{n} {len(edges)}\n" + "".join(f"{u} {v}\n" for u, v in edges)
        p0.stdin.write(init_str)
        p0.stdin.flush()
        p1.stdin.write(init_str)
        p1.stdin.flush()

        for _ in range(n):
            if sum(state.my_units) == 0:
                return 1
            if sum(state.opp_units) == 0:
                return 0
            c0 = sum(1 for p in range(n) if state.controller(p) == 1)
            c1 = sum(1 for p in range(n) if state.controller(p) == -1)
            if c0 == n:
                return 0
            if c1 == n:
                return 1

            s0_lines = []
            s1_lines = []
            for p in range(n):
                ca0 = 1 if state.can_assign_for(p, 1) else 0
                ca1 = 1 if state.can_assign_for(p, -1) else 0
                s0_lines.append(f"{state.my_units[p]} {state.my_tol[p]} {state.opp_units[p]} {state.opp_tol[p]} {ca0}\n")
                s1_lines.append(f"{state.opp_units[p]} {state.opp_tol[p]} {state.my_units[p]} {state.my_tol[p]} {ca1}\n")

            p0.stdin.write("".join(s0_lines))
            p0.stdin.flush()
            p1.stdin.write("".join(s1_lines))
            p1.stdin.flush()

            a0 = [int(p0.stdout.readline().strip()) for _ in range(5)]
            sp0_raw = p0.stdout.readline().strip()
            sp0 = None if sp0_raw == "NONE" else int(sp0_raw)

            a1 = [int(p1.stdout.readline().strip()) for _ in range(5)]
            sp1_raw = p1.stdout.readline().strip()
            sp1 = None if sp1_raw == "NONE" else int(sp1_raw)

            state.step(a0, sp0, a1, sp1)

        diff = state.score_diff()
        return 0 if diff > 0 else (1 if diff < 0 else -1)
    finally:
        for p in (p0, p1):
            try:
                p.kill()
                p.wait(timeout=2)
            except Exception:
                pass


if __name__ == "__main__":
    if len(sys.argv) == 4:
        print(run_referee(sys.argv[1], sys.argv[2], int(sys.argv[3])))
