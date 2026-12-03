# 11 — Ghost in the Cell (`ghost-in-the-cell`)

- **Archetype:** Weighted-Graph Territory & Production Capture (1v1)
- **Turn Limits:** `1000 ms` turn 1, `50 ms` per turn
- **Verified Test Result:** Beat league `boss` **`1517` vs `97`** (`ranking: 0 1`)

## Key Rules & Edge Cases
- Graph distances `dist[f1][f2]` determine troop travel turns; neutral/enemy factories with high `production` (`0..3`) compound advantage every turn.
- Over-sending cyborgs leaves your own factory vulnerable to counter-attack.

## Algorithm & Optimization Principles
1. **Production-Per-Cost-Turn Ratio:** Score candidate target factories by `(prod + 0.4) / ((target_cyborgs + 1) * (dist + 1))`.
2. **Exact-Force Allocation:** Send `min(avail, target_cyborgs + 2)` rather than emptying the source factory, keeping a garrison behind.

## Transferable ODC Qualifier Lessons
- **Graph capture ROI:** Always normalize target value by `cost * distance` (return on investment per turn-distance) and never over-commit all defenders.
