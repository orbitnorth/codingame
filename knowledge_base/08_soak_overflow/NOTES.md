# 08 — Soak Overflow — Summer Challenge 2025 (`soak-overflow`)

- **Archetype:** Synchronous Tactical Grid Combat & Territory Control (1v1)
- **Turn Limits:** `1000 ms` turn 1, `50 ms` per turn (100 turns max; 20 turns in Wood 4 tutorial)
- **Verified Test Result:** Fixed Wood 4 objective (`MOVE` to `(6,1)` / `(6,3)`) + full tactical combat for Bronze+

## Key Rules & Edge Cases
- Output format is `<agentId>;<action1>;<action2>` — one line per living friendly agent.
- Wood 4 has **no opponent agents** (`opp_agents` empty) and tests basic movement to `(6,1)` and `(6,3)`; higher leagues introduce `SHOOT`, `THROW` splash bombs, cover (`tileType` 1/2), and territory scoring.
- Never walk onto cover/obstacle tiles (`tileType != 0`).

## Algorithm & Optimization Principles
1. **Optimal-Range Positioning:** Step toward nearest enemy if Manhattan distance > `optimalRange`, avoiding cover tiles (`grid[ny][nx] == 0`).
2. **Combat Priority:** `THROW` splash bomb if `bombs > 0` and `2 <= dist <= 4` (avoids self-splash), else `SHOOT` if `cooldown == 0` and in range, else `HUNKER_DOWN` for damage reduction.
3. **League-Safe Fallback:** Handle empty `opp_agents` gracefully for Wood 4 tutorial objectives.

## Transferable ODC Qualifier Lessons
- **Always read `tileType` / cover rules** before moving; invalid moves onto obstacles or friendly tiles can fail or waste turns.
- **Combine movement + combat** on the same turn when the protocol supports `;`-chained actions (`MOVE x y;SHOOT id`).
