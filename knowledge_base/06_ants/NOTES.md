# 06 — Spring Challenge 2023 — Ants (`spring-challenge-2023-ants`)

- **Archetype:** Hex-Graph Resource Allocation & Colony Expansion (1v1)
- **Turn Limits:** `1000 ms` turn 1, `100 ms` per turn
- **Verified Test Result:** Beat league `boss` **`480` vs `90`** (`ranking: 0 1`)

## Key Rules & Edge Cases
- Cell `type`: `0` empty, `1` eggs (grow ant count), `2` crystals (score points).
- `LINE source target strength` uses shortest-path BFS internally and distributes ants proportionally to `strength`.
- Spreading ants too thin across too many `LINE`s weakens every chain and loses contested crystals.

## Algorithm & Optimization Principles
1. **Precomputed Multi-Source BFS:** Compute `dist[cell]` and `nearest_base[cell]` once at initialization.
2. **Phase-Weighted Resource Scoring:** Early game (`turn < 20` and `total_my_ants < 45`), apply a `2.2x` weight to eggs (`type == 1`) to compound colony size, then pivot to crystals (`type == 2`) scored by `min(resources, 40) / (dist + 1)`.
3. **Line-Count Cap:** Limit active `LINE`s to `clamp(total_my_ants // 6 + 1, 2, 6)` so chains remain saturated.

## Transferable ODC Qualifier Lessons
- **Economy-first early game:** In games with growth resources (eggs/income/spawners), compounding production early dominates raw point-grabbing later.
- **Cap active fronts** proportional to your unit count so you don't dilute strength.
