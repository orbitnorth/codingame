# 01 — Mad Pod Racing (`mad-pod-racing`)

- **Archetype:** Continuous 2D Physics & Control (1v1 racing, 2 pods from Gold+)
- **Turn Limits:** `1000 ms` turn 1, `75 ms` per turn (`16000 × 9000` map, checkpoint radius `600`)
- **Progress Achieved:** Promoted **Wood 3 → Wood 2 → Wood 1 → Bronze → Silver (#8 / 75,134, eligible for Gold promotion)**

## Key Rules & Edge Cases
- Pods have inertia (`vx, vy` persist with `0.85` damping per turn); aiming directly at the checkpoint causes wide overshoots on sharp turns.
- One `BOOST` per race (`x y BOOST`).
- Turn-angle cap is `18°` per turn; if `abs(nextCheckpointAngle) > 90`, applying thrust `100` pushes you away from the checkpoint.

## Algorithm & Optimization Principles
1. **Velocity / Drift Compensation:** Track `vx = x - prev_x`, `vy = y - prev_y` and aim at `(nextCheckpointX - 3 * vx, nextCheckpointY - 3 * vy)` so the pod curves smoothly into the checkpoint apex.
2. **Smooth Angle-Based Thrust Scaling:** `0` when `abs(angle) > 90`, linear ramp `[20..100]` for `45 < abs(angle) <= 90`, `100` when aligned.
3. **Boost Timing:** Save `BOOST` for a long straight (`abs(angle) < 10` and `dist > 4500`).
4. **Gold+ Scaling (2 Pods):** Assign one pod as **Racer** (using the physics controller + checkpoint lookahead) and one as **Blocker/Interceptor** (targeting the opponent's lead pod or next checkpoint when ahead).

## Transferable ODC Qualifier Lessons
- In any continuous-space CodinGame bot game, **always subtract velocity drift (`k * v`) from your target** rather than aiming at raw target coordinates.
- Track previous positions when `vx, vy` are not explicitly provided in `stdin`.
