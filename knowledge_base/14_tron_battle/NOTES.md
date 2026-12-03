# 14 — Tron Battle (`tron-battle`)

- **Archetype:** 2–4 Player Simultaneous/Sequential Light-Cycle Survival
- **Turn Limits:** `1000 ms` turn 1, `100 ms` per turn (`30 × 20` grid)
- **Algorithm:** Voronoi Territory + Flood-Fill Reachable Area + Degree Tie-Breaker

## Key Rules & Edge Cases
- Players eliminated have `X0 == -1`; their trails are removed from the grid! Always clear eliminated players' trails (`trails.pop(i, None)`).
- In 2–4 player FFA, surviving longer than opponents is the primary TrueSkill objective.

## Algorithm & Optimization Principles
1. **Voronoi Territory (`dist_me < dist_opp`):** Run BFS from our candidate next cell `(nx, ny)` and multi-source BFS from all opponent heads; count cells we can reach strictly faster than any opponent.
2. **Reachable Area & Degree Tie-Breaker:** Break ties by total reachable flood-fill area (`len(dist_me)`) and local open-neighbor degree (`free_deg`) to avoid narrow corridors.

## Transferable ODC Qualifier Lessons
- **Voronoi partitioning** is the gold-standard heuristic for grid territory/survival games (`Tron`, `Snake`, `Cellularena`): cells closer to you than any opponent approximate your safe future lifespan.
