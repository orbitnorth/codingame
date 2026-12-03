# 12 — Seabed Security — Fall Challenge 2023 (`seabed-security`)

- **Archetype:** Partial-Observability Drone Scanning & Risk/Reward Surfacing (1v1)
- **Turn Limits:** `1000 ms` turn 1, `50 ms` per turn (`10000 × 10000` map)
- **Verified Test Result:** Beat league `boss` **`72` vs `20`** (`ranking: 0 1`)

## Key Rules & Edge Cases
- Scans are only scored when a drone surfaces (`y <= 500`); getting hit by a monster (`type == -1`) drops unsaved scans!
- `light = 1` costs `5` battery and expands vision radius from `800` to `2000`.
- First-to-surface bonus doubles points for each creature/color/type.

## Algorithm & Optimization Principles
1. **Batch-and-Surface Threshold:** Surface immediately when carrying `>= 3` unsaved scans or when no unscanned fish remain.
2. **Visible-First, Radar-Guided Exploration:** Lock onto closest unscanned visible fish, else follow directional `radarBlip`s (`TL`/`TR`/`BL`/`BR`).
3. **Monster Repulsion & Battery-Gated Light:** Steer away from monsters within `1600` units and pulse `light = 1` every 2nd turn in deeper water (`y > 2200`) when `battery >= 5`.

## Transferable ODC Qualifier Lessons
- **Bank points before risk compounds:** In push-your-luck / carry-and-deposit games, surfacing/depositing at a threshold (`>= 3`) beats greedy over-holding.
