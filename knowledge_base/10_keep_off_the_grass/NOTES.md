# 10 — Keep Off The Grass (`keep-off-the-grass-fall-challenge-2022`)

- **Archetype:** Simultaneous Territory Marking & Recycler Economy (1v1)
- **Turn Limits:** `1000 ms` turn 1, `50 ms` per turn
- **Verified Test Result:** Beat league `boss` **`50` vs `1`** (`ranking: 0 1`)

## Key Rules & Edge Cases
- `10` matter per `SPAWN` or `BUILD`; opposing units on the same tile cancel `1 for 1`.
- Tiles with `scrapAmount == 0` become impassable **Grass**.
- A unit cannot both `SPAWN` and `MOVE` on the same turn, and `BUILD` cancels moves/spawns on that tile.

## Algorithm & Optimization Principles
1. **Frontier Spawning:** Rank `canSpawn == 1` tiles by the number of adjacent non-owned scrap tiles so new units enter contested space immediately.
2. **Unit Splitting (`adj[u_i % len(adj)]`):** When a tile has multiple units and multiple adjacent unclaimed tiles, split units `1` per direction to maximize territory marked per turn.
3. **Global Target Fallback:** If surrounded only by owned tiles, `MOVE` the stack toward the nearest unclaimed/enemy scrap tile.

## Transferable ODC Qualifier Lessons
- **Frontier-first spawning:** Always spawn units on the active border rather than deep in your safe backline.
- **Spread stacks across neighbors** in territory-painting games to claim multiple tiles per turn.
