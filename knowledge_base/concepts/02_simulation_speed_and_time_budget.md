# Concept 2 — Simulation Speed, `50 ms` Budgets & Time Management

## 1. The `50 ms` Hard-Stop Rule
CodinGame runs bots in virtualized containers with occasional CPU jitter. A single turn exceeding `50 ms` (or `100 ms` / `1000 ms` turn 1) causes **immediate `-1` elimination**.
- **Target `35–40 ms`** for `50 ms` turns (`80–85 ms` for `100 ms` turns, `850 ms` for `1000 ms` turn 1).
- **Fallback-First Pattern:** Always compute a valid, safe greedy action *before* entering any search loop.
- **Batch Clock Checks:** Calling `time.perf_counter()` (or `std::chrono`) every iteration adds syscall overhead; check every `64` or `128` iterations (`if (iters & 127) == 0:`).

## 2. Making Simulations Fast (Python & C++)
### In Python (used in `bots/` & `knowledge_base/`):
- **Avoid heavy object allocation in hot loops:** Represent states with tuples, flat lists, or ints rather than creating custom class instances inside rollouts.
- **Precompute static geometry on Turn 1:** Build neighbor lists, `dist[u][v]`, and sector maps during initialization.
- **No `stderr` inside simulation loops:** Printing to `stderr` inside rollouts can trigger TLE even when the math is fast.

### In C++ (for `100,000+` rollouts in `50 ms`):
- **Bitboards (`uint64_t`):** Pack grids (`<= 64` cells, or `uint64_t[N]`) into bitmasks so collision/neighbor checks execute in 1 CPU cycle (`__builtin_ctzll`, `__builtin_popcountll`).
- **Undo Moves vs. Cloning:** Mutate state in place and revert via a tiny undo struct instead of heap-allocating/copying `std::vector`s at every tree node.
- **Flat Arrays & `inline`:** Use fixed-size `std::array` / stack structs (`SoA` over `AoS`) for CPU cache locality.
