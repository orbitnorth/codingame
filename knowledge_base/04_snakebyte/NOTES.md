# 04 — SnakeByte — Winter Challenge 2026 (`winter-challenge-2026-snakebyte`)

- **Archetype:** Simultaneous Multi-Snake Grid Platformer & Resource Control (1v1)
- **Turn Limits:** `1000 ms` turn 1, `50 ms` per turn (max 200 turns)
- **Verified Test Result:** Beat league `boss` **`5` vs `0`** (`ranking: 0 1`)

## Key Rules & Edge Cases
- Multiple snakebots per player (`id UP/DOWN/LEFT/RIGHT` separated by `;`).
- Reversing directly into your own neck (`body[1]`) or hitting `#` / another snake body destroys/blocks the snake.
- Two friendly snakebots heading to the same cell or power source waste moves or collide.

## Algorithm & Optimization Principles
1. **BFS Shortest-Path to Unclaimed Power Sources:** Run BFS per snakebot from `body[0]`, ignoring `#`, occupied segments (`body[:-1]`), and immediate neck reversal.
2. **Target & Cell Reservation:** Add chosen power sources to `claimed_targets` and the next head cell `(hx+dx, hy+dy)` to `occupied` so friendly snakes split targets and never head-on collide.
3. **Safe Fallback:** If no power source is reachable via BFS, pick any safe non-neck, non-wall, non-occupied neighbor.

## Transferable ODC Qualifier Lessons
- **Grid BFS + reservation:** In multi-unit grid games under `50 ms`, per-unit BFS with shared `claimed_targets` and `occupied_next_cells` prevents self-collisions and duplicate work.
- **Always keep a valid fallback move** when BFS finds no reachable goal.
