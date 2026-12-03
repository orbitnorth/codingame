#!/usr/bin/env python3
"""Copy-pasteable, stdlib-only CodinGame algorithm snippets (Python 3.10+).

Included building blocks:
- multi_source_bfs: O(V + E) flat-array shortest distances
- voronoi_partition: territory count excluding mutually unreachable cells
- hungarian_min_cost: O(n^3) exact min-cost assignment (handles empty & rows > cols)
- Dinic: O(E sqrt(V)) max-flow on unit networks using iterative DFS
- ZobristTable: deterministic 64-bit XOR hashing for transposition tables
- beam_search: anytime width-bounded search with optional state deduplication
- simulated_annealing: anytime maximizing SA with batched clock checks

Run `python -B algorithms_snippets.py` to execute deterministic self-tests.
"""

from __future__ import annotations

from collections import deque
import inspect
import itertools
import math
import random
import time
from typing import Any, Callable, Iterable, Sequence

INF = 10**9


def _is_expired(deadline: Any) -> bool:
    if hasattr(deadline, "expired"):
        return bool(deadline.expired())
    return time.perf_counter() >= float(deadline)


def multi_source_bfs(
    sources: Iterable[int],
    neighbors: Sequence[Sequence[int]],
    blocked: Iterable[int] | None = None,
) -> list[int]:
    """Compute shortest-path distances from `sources` on an unweighted graph."""
    n = len(neighbors)
    dist = [INF] * n
    if blocked is None:
        blocked_set: set[int] | frozenset[int] = frozenset()
    elif isinstance(blocked, (set, frozenset)):
        blocked_set = blocked
    else:
        blocked_set = set(blocked)

    q: deque[int] = deque()
    for s in sources:
        if 0 <= s < n and s not in blocked_set and dist[s] == INF:
            dist[s] = 0
            q.append(s)

    while q:
        u = q.popleft()
        nd = dist[u] + 1
        for v in neighbors[u]:
            if v not in blocked_set and dist[v] == INF:
                dist[v] = nd
                q.append(v)

    return dist


def voronoi_partition(
    my_sources: Iterable[int],
    opp_sources: Iterable[int],
    neighbors: Sequence[Sequence[int]],
    blocked: Iterable[int] | None = None,
) -> tuple[int, int, int]:
    """Return (my_cells, opp_cells, contested) excluding mutually unreachable cells."""
    my_dist = multi_source_bfs(my_sources, neighbors, blocked)
    opp_dist = multi_source_bfs(opp_sources, neighbors, blocked)

    my_cells = 0
    opp_cells = 0
    contested = 0
    for dm, do in zip(my_dist, opp_dist):
        if dm == INF and do == INF:
            continue
        if dm < do:
            my_cells += 1
        elif do < dm:
            opp_cells += 1
        else:
            contested += 1

    return my_cells, opp_cells, contested


def _hungarian_square_or_wide(matrix: Sequence[Sequence[int | float]]) -> list[int]:
    """Solve min-cost assignment where rows <= cols; returns col_for_row."""
    n = len(matrix)
    m = len(matrix[0])
    u = [0.0] * (n + 1)
    v = [0.0] * (m + 1)
    p = [0] * (m + 1)
    way = [0] * (m + 1)

    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [math.inf] * (m + 1)
        used = [False] * (m + 1)

        while True:
            used[j0] = True
            i0 = p[j0]
            delta = math.inf
            j1 = 0
            row_i0 = matrix[i0 - 1]
            u_i0 = u[i0]

            for j in range(1, m + 1):
                if not used[j]:
                    cur = row_i0[j - 1] - u_i0 - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j

            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta

            j0 = j1
            if p[j0] == 0:
                break

        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break

    col_for_row = [-1] * n
    for j in range(1, m + 1):
        if p[j] != 0:
            col_for_row[p[j] - 1] = j - 1
    return col_for_row


def hungarian_min_cost(cost_matrix: list[list[int | float]]) -> tuple[float, list[int]]:
    """O(n^3) exact min-cost bipartite assignment.

    - Empty input `[]` or `[[]]` returns `(0, [])`.
    - When `rows <= cols`, returns `(total_cost, col_for_row)` of length `rows`.
    - When `rows > cols`, transposes internally and returns `col_for_row` of
      length `rows` with `-1` for unassigned rows.
    """
    if not cost_matrix or not cost_matrix[0]:
        return 0, []

    rows = len(cost_matrix)
    cols = len(cost_matrix[0])

    if rows <= cols:
        col_for_row = _hungarian_square_or_wide(cost_matrix)
    else:
        transposed = [[cost_matrix[r][c] for r in range(rows)] for c in range(cols)]
        row_for_col = _hungarian_square_or_wide(transposed)
        col_for_row = [-1] * rows
        for c, r in enumerate(row_for_col):
            col_for_row[r] = c

    total_cost = sum(cost_matrix[r][c] for r, c in enumerate(col_for_row) if c != -1)
    return total_cost, col_for_row


class Dinic:
    """Max-flow solver using Dinic's level graph + iterative DFS (no recursion limit)."""

    def __init__(self, n: int) -> None:
        self.n = n
        self.graph: list[list[list[int]]] = [[] for _ in range(n)]

    def add_edge(self, u: int, v: int, cap: int) -> None:
        if u == v or cap <= 0:
            return
        fwd_idx = len(self.graph[u])
        rev_idx = len(self.graph[v])
        self.graph[u].append([v, rev_idx, cap])
        self.graph[v].append([u, fwd_idx, 0])

    def _bfs(self, s: int, t: int, level: list[int]) -> bool:
        for i in range(self.n):
            level[i] = -1
        level[s] = 0
        q: deque[int] = deque([s])
        graph = self.graph

        while q:
            u = q.popleft()
            next_lvl = level[u] + 1
            for v, _rev, cap in graph[u]:
                if cap > 0 and level[v] < 0:
                    level[v] = next_lvl
                    if v == t:
                        return True
                    q.append(v)

        return level[t] >= 0

    def max_flow(self, s: int, t: int) -> int:
        if s == t:
            return 0

        flow = 0
        level = [-1] * self.n
        graph = self.graph

        while self._bfs(s, t, level):
            it = [0] * self.n
            path_u = [s]
            path_ei: list[int] = []

            while path_u:
                u = path_u[-1]
                if u == t:
                    pushed = graph[path_u[0]][path_ei[0]][2]
                    for k in range(1, len(path_ei)):
                        cap = graph[path_u[k]][path_ei[k]][2]
                        if cap < pushed:
                            pushed = cap

                    flow += pushed
                    backtrack_to = len(path_ei)
                    for k in range(len(path_ei)):
                        edge = graph[path_u[k]][path_ei[k]]
                        edge[2] -= pushed
                        graph[edge[0]][edge[1]][2] += pushed
                        if edge[2] == 0 and k < backtrack_to:
                            backtrack_to = k

                    while len(path_ei) > backtrack_to:
                        path_u.pop()
                        path_ei.pop()
                    it[path_u[-1]] += 1
                    continue

                adj = graph[u]
                adj_len = len(adj)
                idx = it[u]
                next_lvl = level[u] + 1
                advanced = False

                while idx < adj_len:
                    v, _rev, cap = adj[idx]
                    if cap > 0 and level[v] == next_lvl:
                        it[u] = idx
                        path_ei.append(idx)
                        path_u.append(v)
                        advanced = True
                        break
                    idx += 1

                if not advanced:
                    it[u] = idx
                    path_u.pop()
                    if path_ei:
                        path_ei.pop()
                        it[path_u[-1]] += 1

        return flow


class ZobristTable:
    """Deterministic 64-bit Zobrist hash table for board/grid transposition tables."""

    def __init__(self, num_cells: int, num_pieces: int, seed: int = 20261203) -> None:
        rng = random.Random(seed)
        self.table = [
            [rng.getrandbits(64) for _ in range(num_pieces)]
            for _ in range(num_cells)
        ]
        self.side_key = rng.getrandbits(64)

    def hash_state(self, cell_pieces: Iterable[tuple[int, int]], side: int = 0) -> int:
        h = self.side_key if (side & 1) else 0
        table = self.table
        for cell, piece in cell_pieces:
            h ^= table[cell][piece]
        return h

    def toggle(self, h: int, cell: int, piece: int) -> int:
        return h ^ self.table[cell][piece]

    def toggle_side(self, h: int) -> int:
        return h ^ self.side_key


def beam_search(
    root: Any,
    expand_fn: Callable[[Any], Iterable[tuple[Any, Any]]],
    eval_fn: Callable[[Any], float],
    width: int,
    max_depth: int,
    deadline: Any,
    state_key: Callable[[Any], Any] | None = None,
) -> list[Any]:
    """Anytime beam search returning the best action sequence found before `deadline`."""
    if width <= 0 or max_depth <= 0:
        return []

    beam: list[tuple[float, int, Any, list[Any]]] = [(eval_fn(root), 0, root, [])]
    uid = 1

    for _depth in range(max_depth):
        if _is_expired(deadline):
            break

        candidates: list[tuple[float, int, Any, list[Any]]] = []
        seen: dict[Any, int] = {}
        iters = 0
        aborted = False

        for _score, _id, state, path in beam:
            for action, next_state in expand_fn(state):
                if (iters & 63) == 0 and _is_expired(deadline):
                    aborted = True
                    break
                iters += 1

                ns_score = eval_fn(next_state)
                if state_key is not None:
                    key = state_key(next_state)
                    prev_idx = seen.get(key)
                    if prev_idx is not None:
                        if ns_score > candidates[prev_idx][0]:
                            candidates[prev_idx] = (ns_score, uid, next_state, path + [action])
                            uid += 1
                        continue
                    seen[key] = len(candidates)

                candidates.append((ns_score, uid, next_state, path + [action]))
                uid += 1

            if aborted:
                break

        if aborted or not candidates:
            break

        candidates.sort(key=lambda item: item[0], reverse=True)
        beam = candidates[:width]

    return beam[0][3] if beam else []


def _accepts_rng_arg(mutate_fn: Callable[..., Any]) -> bool:
    try:
        params = list(inspect.signature(mutate_fn).parameters.values())
    except (TypeError, ValueError):
        return False
    positional = [
        p
        for p in params
        if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    ]
    has_varargs = any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in params)
    return len(positional) >= 2 or has_varargs


def simulated_annealing(
    init_sol: Any,
    score_fn: Callable[[Any], float],
    mutate_fn: Callable[..., Any],
    deadline: Any,
    t0: float = 100.0,
    t1: float = 0.1,
    seed: int | None = None,
    rng: random.Random | None = None,
) -> Any:
    """Anytime Simulated Annealing that maximizes `score_fn(sol)` until `deadline`."""
    if rng is not None:
        rng_obj = rng
    elif seed is not None:
        rng_obj = random.Random(seed)
    else:
        rng_obj = random.Random()

    if hasattr(deadline, "start") and hasattr(deadline, "deadline"):
        start = float(deadline.start)
        end = float(deadline.deadline)
    else:
        start = time.perf_counter()
        end = float(deadline)

    total_t = max(1e-9, end - start)
    t0_safe = max(t0, 1e-9)
    t1_safe = max(t1, 1e-9)
    temp = t0_safe
    pass_rng = _accepts_rng_arg(mutate_fn)

    curr = init_sol
    curr_score = score_fn(curr)
    best = curr
    best_score = curr_score

    iters = 0
    while True:
        if (iters & 63) == 0:
            now = time.perf_counter()
            if now >= end:
                break
            frac = min(1.0, max(0.0, (now - start) / total_t))
            temp = t0_safe * ((t1_safe / t0_safe) ** frac)

        cand = mutate_fn(curr, rng_obj) if pass_rng else mutate_fn(curr)
        cand_score = score_fn(cand)
        delta = cand_score - curr_score

        if delta >= 0 or rng_obj.random() < math.exp(delta / max(temp, 1e-12)):
            curr = cand
            curr_score = cand_score
            if curr_score > best_score:
                best = curr
                best_score = curr_score

        iters += 1

    return best


def _run_self_tests() -> None:
    # 1. multi_source_bfs & voronoi_partition (including mutually unreachable cells)
    # Graph:
    # 0 - 1 - 2 - 3 - 4    and isolated component 5 - 6
    neighbors = [
        [1],       # 0
        [0, 2],    # 1
        [1, 3],    # 2
        [2, 4],    # 3
        [3],       # 4
        [6],       # 5 (unreachable from 0..4)
        [5],       # 6 (unreachable from 0..4)
    ]
    dist = multi_source_bfs([0], neighbors, blocked={3})
    assert dist == [0, 1, 2, INF, INF, INF, INF], f"Unexpected BFS dist: {dist}"

    # No blocked cells: 0 vs 4 -> {0,1} mine (2), {3,4} opp (2), {2} contested (1); {5,6} excluded
    my_c, opp_c, cont_c = voronoi_partition([0], [4], neighbors)
    assert (my_c, opp_c, cont_c) == (2, 2, 1), f"Unexpected Voronoi: {(my_c, opp_c, cont_c)}"

    # Blocked cell 2 separates 0..1 from 3..4; 2, 5, 6 are all mutually unreachable
    my_c2, opp_c2, cont_c2 = voronoi_partition([0], [4], neighbors, blocked={2})
    assert (my_c2, opp_c2, cont_c2) == (2, 2, 0), f"Unexpected blocked Voronoi: {(my_c2, opp_c2, cont_c2)}"

    # 2. hungarian_min_cost: empty, square, wide (rows < cols), tall (rows > cols), negative costs
    assert hungarian_min_cost([]) == (0, [])
    assert hungarian_min_cost([[]]) == (0, [])

    sq = [[4, 1, 3], [2, 0, 5], [3, 2, 2]]
    cost_sq, assign_sq = hungarian_min_cost(sq)
    assert cost_sq == 5 and len(assign_sq) == 3 and len(set(assign_sq)) == 3

    wide = [[10, 2, 9, 5], [1, 8, 7, 4]]
    cost_w, assign_w = hungarian_min_cost(wide)
    assert cost_w == 3 and assign_w == [1, 0], f"Unexpected wide assignment: {(cost_w, assign_w)}"

    tall = [
        [10, 2],
        [5, 8],
        [1, 9],
        [7, 3],
    ]
    cost_t, assign_t = hungarian_min_cost(tall)
    # Best: row 0 -> col 1 (2) or row 3 -> col 1 (3), row 2 -> col 0 (1) => 1 + 2 = 3
    assert cost_t == 3, f"Unexpected tall cost: {cost_t}"
    assert len(assign_t) == 4, f"Expected length 4, got {len(assign_t)}"
    assert assign_t == [-1, -1, 0, 1] or assign_t == [1, -1, 0, -1]
    assert assign_t.count(-1) == 2

    # Randomized brute-force cross-check on rectangular matrices (including negative costs)
    test_rng = random.Random(42)
    for r_cnt, c_cnt in [(1, 1), (2, 4), (4, 2), (4, 4), (5, 3)]:
        mat = [[test_rng.randint(-10, 20) for _ in range(c_cnt)] for _ in range(r_cnt)]
        got_cost, got_assign = hungarian_min_cost(mat)
        assert len(got_assign) == r_cnt
        chosen = [c for c in got_assign if c != -1]
        assert len(chosen) == min(r_cnt, c_cnt) and len(set(chosen)) == len(chosen)
        if r_cnt <= c_cnt:
            bf = min(
                sum(mat[r][perm[r]] for r in range(r_cnt))
                for perm in itertools.permutations(range(c_cnt), r_cnt)
            )
        else:
            bf = min(
                sum(mat[perm[c]][c] for c in range(c_cnt))
                for perm in itertools.permutations(range(r_cnt), c_cnt)
            )
        assert got_cost == bf, f"Hungarian mismatch: got {got_cost}, bf {bf}"

    # 3. Dinic: standard network + deep chain (> 1500 edges to confirm iterative DFS)
    d = Dinic(6)
    d.add_edge(0, 1, 16)
    d.add_edge(0, 2, 13)
    d.add_edge(1, 2, 10)
    d.add_edge(1, 3, 12)
    d.add_edge(2, 1, 4)
    d.add_edge(2, 4, 14)
    d.add_edge(3, 2, 9)
    d.add_edge(3, 5, 20)
    d.add_edge(4, 3, 7)
    d.add_edge(4, 5, 4)
    assert d.max_flow(0, 5) == 23

    chain_len = 1600
    d_deep = Dinic(chain_len)
    for u in range(chain_len - 1):
        d_deep.add_edge(u, u + 1, 7 if u != 800 else 3)
    assert d_deep.max_flow(0, chain_len - 1) == 3

    # 4. ZobristTable: deterministic & reversible XOR
    zt1 = ZobristTable(16, 4)
    zt2 = ZobristTable(16, 4)
    h1 = zt1.hash_state([(0, 1), (5, 2), (12, 0)], side=1)
    h2 = zt2.hash_state([(12, 0), (0, 1), (5, 2)], side=1)
    assert h1 == h2 and h1 != 0
    h3 = zt1.toggle(h1, 5, 2)
    h3 = zt1.toggle_side(h3)
    assert h3 == zt1.hash_state([(0, 1), (12, 0)], side=0)

    # 5. beam_search: grid goal-seeking with state deduplication
    def grid_expand(pos: tuple[int, int]) -> list[tuple[str, tuple[int, int]]]:
        x, y = pos
        return [("R", (x + 1, y)), ("U", (x, y + 1)), ("L", (x - 1, y)), ("D", (x, y - 1))]

    def grid_eval(pos: tuple[int, int]) -> float:
        return -(abs(3 - pos[0]) + abs(2 - pos[1]))

    path = beam_search(
        root=(0, 0),
        expand_fn=grid_expand,
        eval_fn=grid_eval,
        width=4,
        max_depth=5,
        deadline=time.perf_counter() + 0.5,
        state_key=lambda p: p,
    )
    assert len(path) == 5
    fx, fy = 0, 0
    for step in path:
        if step == "R":
            fx += 1
        elif step == "L":
            fx -= 1
        elif step == "U":
            fy += 1
        elif step == "D":
            fy -= 1
    assert (fx, fy) == (3, 2), f"Expected (3, 2), got {(fx, fy)} via {path}"

    # 6. simulated_annealing: deterministic seeded maximization
    target = [1, -1, 1, 1, -1, 1, -1, -1]
    init = [-1] * len(target)

    def sa_score(sol: list[int]) -> float:
        return float(sum(1 for a, b in zip(sol, target) if a == b))

    def sa_mutate(sol: list[int], r: random.Random) -> list[int]:
        nxt = sol[:]
        idx = r.randrange(len(nxt))
        nxt[idx] = -nxt[idx]
        return nxt

    best_sa = simulated_annealing(
        init_sol=init,
        score_fn=sa_score,
        mutate_fn=sa_mutate,
        deadline=time.perf_counter() + 0.05,
        t0=5.0,
        t1=0.05,
        seed=12345,
    )
    assert sa_score(best_sa) == float(len(target)), f"SA score={sa_score(best_sa)}"


if __name__ == "__main__":
    _run_self_tests()
    print("algorithms_snippets.py: all self-tests passed.")
