# Technique 5 — Bipartite Assignment (Hungarian) & Max-Flow (Dinic)

Bridges the multi-unit coordination gap in [Archetype 3 — Multi-Agent Squads & Economy Pipelines](../archetypes/03_multi_agent_squads_and_economy.md): instead of greedy dogpiling, compute globally optimal `(unit, task)` matchings or capacitated multi-unit flows in polynomial time.

---

## 1. When to Use
- You control `U` friendly units (`2..20`) and must assign them to `T` distinct targets, bases, intercept points, or lanes where **greedy nearest-first fails** (*SnakeByte*, *Fantastic Bits*, *Spider Attack*, *Ants*).
- Examples:
  - **1-to-1 Matching (Hungarian):** `3` heroes vs `3` incoming threats, `4` snakebots vs `8` power sources, or `2` wizards vs `5` Snaffles.
  - **Capacitated / Multi-Unit Routing (Dinic Max-Flow):** Assigning `N` ants or cyborgs across supply/demand nodes with edge capacities or single-unit-per-cell vertex capacities.

---

## 2. Greedy Marginal-Gain Assignment vs. Exact Hungarian (`O(n^3)`)
| Method | Complexity | When It Wins | When It Fails |
|---|---|---|---|
| **Greedy Sort** (sort all `(unit, task)` edges by cost, greedily claim) | `O(U·T log(U·T))` | Costs are well-separated; `U, T > 40` under tight `50 ms` Python budget | **Symmetric / bottleneck traps:** Unit A steals the only nearby target from Unit B, forcing Unit B onto a far target with huge total cost |
| **Exact Hungarian** (Kuhn-Munkres / Jonker-Volgenant) | `O(n³)` (`n = max(U, T)`) | `U, T <= 30`; guarantees minimum total cost across all units simultaneously | Cost matrix changes dynamically *after* assignment (e.g., collision blocking mid-path requires a second pass or flow) |

**Rule of Thumb:** For `n <= 25`, Hungarian takes `< 0.5 ms` in Python and `< 0.02 ms` in C++. Keep a greedy fallback only if `n` can spike above `50` in late-game swarms.

---

## 3. Exact Hungarian (`O(n³)`) — Matrix Setup & Edge Cases
Given a rectangular `U × T` cost matrix `cost[u][t]` (to **maximize** utility `val[u][t]`, negate it: `cost[u][t] = -val[u][t]`):

1. **Infeasible Pairs:** Set forbidden `(u, t)` pairs (unreachable cell, wrong unit role) to `INF = 10**9`, and filter out any returned assignment whose cost is `>= INF // 2` as unassigned.
2. **Rectangular Padding & Auto-Transpose:**
   - If `U <= T`: pad/solve directly in `O(U² · T)` using `1`-indexed potential arrays `(u, v, p, way)`; every row `0..U-1` receives a distinct column `col_for_row[u]`.
   - If `U > T` (more units than tasks): **transpose** the matrix internally (`T × U`), solve `T <= U`, and invert the matching so `col_for_row[u]` has length `U` with `-1` for idle/unassigned units (which can then fall back to patrol or escort).
3. **Empty Input:** Return `(0, [])` cleanly if `cost_matrix` is `[]` or `[[]]`.

Use the tested, zero-dependency `hungarian_min_cost(cost_matrix)` implementation in [algorithms_snippets.py](../templates/algorithms_snippets.py) (which handles empty inputs and `rows > cols` auto-transposition cleanly).

### Contest Integration Pattern (e.g., *SnakeByte* / *Spider Attack*)
```python
# Build U x T matrix using BFS/Euclidean cost + threat priority bonus
cost = [[INF] * len(tasks) for _ in range(len(units))]
for i, u in enumerate(units):
    for j, t in enumerate(tasks):
        d = bfs_dist(u, t)
        if d < INF:
            cost[i][j] = d - t.urgency_bonus  # lower cost = higher priority

_, assigned = hungarian_min_cost(cost)
for i, u in enumerate(units):
    j = assigned[i]
    if j != -1 and cost[i][j] < INF // 2:
        command(u, tasks[j])
    else:
        command(u, safe_fallback_patrol(u))
```

---

## 4. Max-Flow & Dinic's Algorithm (`O(E √V)` on Unit Networks)
When multiple units can share a target (capacity `> 1`) or paths compete for limited **edge/cell capacities**, model the problem as a **flow network**:

1. **Supply–Demand Allocation (*Ants*, *Ghost in the Cell*):**
   - Add directed edge `SOURCE -> my_node[i]` with capacity `available_units[i]` (keeping a safety garrison behind, e.g., `max(0, cyborgs - garrison)`).
   - Add edges `my_node[i] -> target[j]` (or along graph edges) with capacity `INF` (or lane limit) when reachable within `D` turns.
   - Add `target[j] -> SINK` with capacity `needed_units[j]` (e.g., `enemy_cyborgs + 2` in [11_ghost_in_the_cell](../11_ghost_in_the_cell/NOTES.md), or optimal chain saturation in [06_ants](../06_ants/NOTES.md)).
   - Run Dinic `max_flow(SOURCE, SINK)` and read positive flow `cap_used` on `my_node[i] -> target[j]` edges to dispatch exact troop counts without over-committing.
2. **Vertex-Disjoint / Collision-Free Grid Routing:**
   - Split each grid cell `c` into `c_in -> c_out` with capacity `1`, and connect `u_out -> v_in` for valid neighbor steps. Max-flow finds the maximum number of units that can advance simultaneously without two units occupying the same cell.
3. **Min-Cut Bottleneck Detection:**
   - After `max_flow(SOURCE, SINK)` finishes, run a BFS on residual edges (`edge.cap > 0`) from `SOURCE`. Edges crossing from visited to unvisited nodes form the **minimum cut**—revealing exact choke points to defend or block.

> **Python Safety Note:** Never use recursive DFS inside Dinic on CodinGame—deep flow graphs can hit Python's `1000` recursion limit (`RecursionError`). Use the **iterative DFS** `Dinic` class in [algorithms_snippets.py](../templates/algorithms_snippets.py).

---

## Related Notes & Reference Bots
- [Archetype 3 — Multi-Agent Squads & Economy Pipelines](../archetypes/03_multi_agent_squads_and_economy.md)
- [03_fantastic_bits](../03_fantastic_bits/NOTES.md) — Defense-weighted multi-wizard target splitting
- [04_snakebyte](../04_snakebyte/NOTES.md) — Multi-snake grid target & next-cell reservation
- [05_spider_attack](../05_spider_attack/NOTES.md) — Threat-tier multi-hero interception
- [06_ants](../06_ants/NOTES.md) — Colony supply and line-saturation constraints
- [11_ghost_in_the_cell](../11_ghost_in_the_cell/NOTES.md) — Exact-force garrison & graph reinforcement
- [algorithms_snippets.py](../templates/algorithms_snippets.py) — Ready-to-copy `hungarian_min_cost` and iterative `Dinic`
