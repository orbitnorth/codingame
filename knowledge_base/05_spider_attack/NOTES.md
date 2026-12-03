# 05 — Spider Attack — Spring Challenge 2022 (`spring-challenge-2022`)

- **Archetype:** Multi-Hero Base Defense & Crowd Control (1v1, 3 heroes per player)
- **Turn Limits:** `1000 ms` turn 1, `50 ms` per turn (220 turns max)
- **Verified Test Result:** Beat league `boss` **`1` vs `0`** (`ranking: 0 1`)

## Key Rules & Edge Cases
- `baseX, baseY` is either `(0, 0)` or `(17630, 9000)`; patrol anchors must mirror based on `baseX, baseY`.
- Monsters have `vx, vy` and flags `nearBase` (`1` = inside base radius) and `threatFor` (`1` = heading to our base).
- Higher leagues unlock `WIND`, `SHIELD`, and `CONTROL` spells (`10` mana each).

## Algorithm & Optimization Principles
1. **Threat-Tier Sorting:** Rank monsters by `(threatFor == 1, nearBase == 1, dist_to_base)` so monsters actively threatening our base are always intercepted first.
2. **Velocity-Lead Interception:** Move to `(mx + mvx, my + mvy)` clamped to map bounds so heroes intercept moving targets instead of trailing behind.
3. **Mirrored Patrol Anchors:** When no monster is within `8500` of base, spread the 3 heroes across 3 mirrored patrol points to maximize vision and farming.

## Transferable ODC Qualifier Lessons
- **Mirror coordinates by spawn corner:** Never hardcode `(x, y)` anchors—derive them from `(baseX, baseY)` using `sign_x, sign_y`.
- **Lexicographic threat sorting** cleanly prioritizes urgent defense over greedy farming.
