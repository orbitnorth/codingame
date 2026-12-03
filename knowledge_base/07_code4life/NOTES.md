# 07 — Code4Life (`code4life`)

- **Archetype:** Deterministic State-Machine & Resource Pipeline Optimization (1v1)
- **Turn Limits:** `1000 ms` turn 1, `50 ms` per turn (200 turns max, first to 170 pts)
- **Verified Test Result:** Beat league `boss` **`77` vs `21`** (`ranking: 0 1`)

## Key Rules & Edge Cases
- Moving between modules takes `eta` turns (`eta > 0` requires `WAIT`).
- Robot capacity is `10` molecules and `3` samples.
- Completing a sample grants `expertise` (permanent `-1` cost for that molecule type on future medicines).

## Algorithm & Optimization Principles
1. **Strict Priority State Machine:**
   - If `eta > 0` → `WAIT`
   - If carrying a sample with `0` remaining molecule deficit → `GOTO LABORATORY` / `CONNECT id`
   - If carrying a sample and `sum(storage) < 10` → `GOTO MOLECULES` / `CONNECT <needed_type>`
   - Otherwise → `GOTO DIAGNOSIS` / `CONNECT <best_cloud_sample>`
2. **Efficiency-Per-Molecule Scoring:** Pick cloud samples maximizing `health / max(1, sum(max(0, cost[i] - expertise[i])))`.

## Transferable ODC Qualifier Lessons
- **Pipeline bottlenecks:** Always check completion-ready items (`LABORATORY`) *before* gathering new inputs so you free capacity and compound expertise/bonuses immediately.
