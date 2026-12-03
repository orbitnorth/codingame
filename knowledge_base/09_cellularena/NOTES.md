# 09 — Cellularena — Winter Challenge 2024 (`winter-challenge-2024`)

- **Archetype:** Grid Organism Expansion & Protein Economy (1v1)
- **Turn Limits:** `1000 ms` turn 1, `50 ms` per turn
- **Verified Test Result:** Beat league `boss` **`15` vs `14`** (`ranking: 0 1`)

## Key Rules & Edge Cases
- Each organism requires one action per turn (`requiredActionsCount` lines).
- Growing a `BASIC` organ costs `1` `A` protein; landing on a protein tile (`A/B/C/D`) grants `+3` of that protein.
- Cannot grow onto `WALL` or existing organs (`owner in (0, 1)`).

## Algorithm & Optimization Principles
1. **Protein-First + Open-Degree Heuristic:** Score every valid adjacent `(organ_id, nx, ny)` by `protein_bonus + free_neighbors`, prioritizing `A` (`+20`) and other proteins (`+10`) while preferring open cells over dead-ends.
2. **Claim Tracking:** Track `claimed` cells and decrement `my_a` per action within the same turn so multiple organisms don't target the same cell or overspend protein.

## Transferable ODC Qualifier Lessons
- **Dead-end avoidance (`free_neighbors`):** In territory-expansion grid games, scoring cells by open neighbor degree prevents trapping your own growth frontier.
