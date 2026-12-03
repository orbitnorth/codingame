# 13 — Ocean of Code (`ocean-of-code`)

- **Archetype:** Hidden-Location Naval Duel / Fog-of-War Bayesian Inference (1v1)
- **Turn Limits:** `1000 ms` turn 1, `50 ms` per turn (`15 × 15` grid, `3×3` sectors `1..9`)
- **Verified Test Result:** Runs cleanly (`Status: done`, full 207-frame match with Bayesian tracking & torpedoes)

## Key Rules & Edge Cases
- Turn 0 outputs initial spawn `x y` on a `.` water cell.
- Cannot cross your own visited trail unless you `SURFACE` (which costs `1` life and reveals your sector).
- `TORPEDO` has Manhattan range `4` and `3×3` splash damage (never fire within Manhattan distance `1` of yourself!).

## Algorithm & Optimization Principles
1. **Exact Bayesian Candidate Set (`opp_cands`):** Start with all water cells, then filter/shift/expand `opp_cands` every turn using `opponentOrders` (`MOVE D`, `SURFACE S`, `TORPEDO x y`, `SILENCE`).
2. **Flood-Fill Self-Preservation:** Score each valid move by reachable unvisited water area so you don't box yourself into dead-ends.
3. **Centroid Torpedo Firing:** Fire `TORPEDO` when `torpedoCooldown == 0`, `len(opp_cands) <= 25`, and a candidate near the centroid is at `2 <= dist <= 4`.

## Transferable ODC Qualifier Lessons
- **Exact belief-state tracking:** In hidden-information games, maintaining the exact set of possible opponent coordinates from public action logs turns fog-of-war into near-complete information.
