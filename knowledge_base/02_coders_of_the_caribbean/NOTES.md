# 02 — Coders of the Caribbean (`coders-of-the-caribbean`)

- **Archetype:** Hex-Grid Navigation & Resource Racing (1v1, 1–3 ships)
- **Turn Limits:** `1000 ms` turn 1, `50 ms` per turn (`23 × 21` odd-r hex grid, 200 turns max)
- **Verified Test Result:** Beat league `boss` **`100` vs `15`** (`ranking: 0 1`)

## Key Rules & Edge Cases
- Ships lose `1` rum per turn; max capacity is `100` (surplus wasted).
- Ships have length `3` and momentum/speed `0..2`; `MOVE x y` uses built-in pathing in Wood, while higher leagues unlock `FIRE`, `MINE`, `PORT`/`STARBOARD`, and `FASTER`/`SLOWER`.
- Multiple ships must **not** all chase the same barrel when other barrels are available.

## Algorithm & Optimization Principles
1. **Value/Distance Scoring:** Score each barrel by `(rum + 10) / (dist + 1)` rather than pure distance so high-rum barrels (20 vs 10) are prioritized appropriately.
2. **Target De-duplication (`claimed` set):** Assign each ship a distinct barrel whenever `len(barrels) > len(my_ships)`.
3. **Hex-Distance & End-Game Fallback:** When no barrels remain, pursue enemy ships or hold rum (`WAIT` if ahead) instead of wandering into mines/edges.

## Transferable ODC Qualifier Lessons
- **Multi-unit target splitting:** Never let multiple controlled units greedily lock onto the same resource/target; maintain a `claimed` set or bipartite assignment.
- **Value-per-turn ratio:** Always weight reward by `reward / (distance + overhead)` instead of raw distance.
