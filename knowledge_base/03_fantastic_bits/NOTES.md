# 03 — Fantastic Bits (`fantastic-bits`)

- **Archetype:** Continuous 2D Elastic Physics & Multi-Unit Sports (2v2 wizards, `16001 × 7501` map)
- **Turn Limits:** `1000 ms` turn 1, `100 ms` per turn (200 turns max)
- **Verified Test Result:** Beat league `boss` **`4` vs `0`** (`ranking: 0 1`)

## Key Rules & Edge Cases
- Wizards grab a Snaffle automatically when within radius `400` and **must** `THROW` on the next turn (`state == 1`) or they drop it.
- Goal center is `(16000, 3750)` for `myTeamId == 0` and `(0, 3750)` for `myTeamId == 1`, with goal posts at `y = 1750` and `y = 5750` (radius `300`).
- Higher leagues add `BLUDGER` hazards and spells (`OBLIVIATE`, `PETRIFICUS`, `ACCIO`, `FLIPENDO`) using `myMagic`.

## Algorithm & Optimization Principles
1. **Immediate Max-Power Throw + Defender Avoidance:** When `state == 1`, `THROW` at power `500` toward the opponent's goal, shifting `aim_y` (`2600` or `4900`) away from any opponent wizard guarding `y=3750`.
2. **Defensive-Weighted Snaffle Assignment:** Score Snaffles by `dist + 0.25 * abs(sx - my_goal_x)` so Snaffles threatening our own goal are cleared first, while `claimed_snaffles` splits the 2 wizards onto different targets.
3. **Velocity-Lead Interception:** Aim at `snaffle_pos + snaffle_vel - 0.4 * wizard_vel` at full thrust `150`.

## Transferable ODC Qualifier Lessons
- **Defense-weighted target selection:** Adding a small threat term (`alpha * dist_to_my_base`) naturally balances offense and defense without hardcoding rigid roles.
- **Shot-angle offset:** When aiming at a goal/target, check if an opponent is on the centerline and offset the aim point.
