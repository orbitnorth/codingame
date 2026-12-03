# Archetype 1 — Continuous Physics & Control

- **Representative Problems:** *Mad Pod Racing*, *Fantastic Bits*, *Mars Lander*, *Code vs Zombies*, *Coders Strike Back*
- **Typical Constraints:** 2D continuous coordinates (`16000 × 9000` or similar), `50–100 ms` per turn, persistent velocity `(vx, vy)` with damping, angular turn-rate limits (e.g., `±18°` or `±15°`), and integer rounding.

## Core Mechanics & Pitfalls
1. **Inertia / Drift:** Applying thrust changes acceleration, not position directly. Aiming at raw target `(tx, ty)` causes wide orbiting around checkpoints or targets.
2. **Velocity Tracking:** If `stdin` does not provide `(vx, vy)` directly (e.g., *Mad Pod Racing* Wood/Silver, *Code vs Zombies*), compute `vx = x - prev_x`, `vy = y - prev_y`.
3. **One-Time Resources:** Abilities like `BOOST` or `SHIELD` must be gated by high-value conditions (long straightaway `dist > 4500, abs(angle) < 10`, or imminent high-speed collision).
4. **Forced Turn-After-Grab:** Games like *Fantastic Bits* require an immediate `THROW` on the turn after grabbing a ball (`state == 1`), or the entity is dropped.

## Proven Solution Progression
1. **Level 1 (Reactive Control):**
   - **Drift compensation:** Aim at `(target_x - k * vx, target_y - k * vy)` (`k ≈ 2.5..3.5`).
   - **Angle-scaled thrust:** `0` when `abs(angle) > 90°`, ramp `[20..100]` for `45°..90°`, `100` when aligned.
   - **Velocity-lead interception:** Aim at `target_pos + target_vel - c * my_vel`.
2. **Level 2 (Fast Forward Simulator):**
   - Implement exact `simulate_turn(state, action)` matching the game's rounding/damping/collision rules.
   - Evaluate candidate targets/angles via 1-ply or greedy rollouts (*Code vs Zombies* achieved `83,930` pts / 100% this way).
3. **Level 3 (Legend-Tier Search):**
   - **Genetic Algorithm (GA) / Simulated Annealing:** Represent a genome as a sequence of `K = 6..8` future `(angle, thrust)` pairs, simulate the physics trajectory, score with `eval(final_state)`, and mutate/evolve within the `40 ms` budget.
