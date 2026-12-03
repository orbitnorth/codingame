# Contest Starter Templates & Algorithm Snippets

Ready-to-paste starting points and verified building blocks for **ODC Champions Qualifiers, Semi-Final Optimization, and Grand Final** (`stdin`/`stdout` Bot Programming and Optimization Challenges).

## Contents

- [`bot_template.py`](bot_template.py) — Zero-dependency Python 3 (`3.10+`) starter bot with fast `sys.stdin.readline` parsing, `DeadlineGuard` with batched clock checks, `DEBUG`-guarded `stderr` logging, `MESSAGE` helper, and fallback-first `main()` loop.
- [`opt_template.py`](opt_template.py) — Zero-dependency Python 3 (`3.10+`) Optimization Challenge starter supporting both `"one_shot"` (`TOTAL_BUDGET_S`) and `"multi_turn"` (`FIRST_TURN_BUDGET_S` / `TURN_BUDGET_S`) modes, with `parse_turn(state, first_line)` and `emit_local_score()` (`BENCH_SCORE: <score>` on `stderr`) for `opt_bench.py`.
- [`cpp_bot_template.md`](cpp_bot_template.md) — Self-contained C++17 single-file starter template with `std::chrono::steady_clock` `DeadlineGuard`, `DBG(...)` macro, fast I/O, and compilation flags.
- [`cpp_opt_template.md`](cpp_opt_template.md) — Self-contained C++17 single-file Optimization Challenge template covering `one_shot` and `multi_turn` modes, `#ifdef LOCAL_BENCH` `BENCH_SCORE` output for `opt_bench.py`, and GCC/MSVC compile flags.
- [`algorithms_snippets.py`](algorithms_snippets.py) — Copy-pasteable, self-tested Python 3 implementations of `multi_source_bfs`, `voronoi_partition`, `hungarian_min_cost`, iterative `Dinic` max-flow, `ZobristTable`, `beam_search`, and `simulated_annealing`.
- [`advanced_algorithms.py`](advanced_algorithms.py) — Copy-pasteable, self-tested Python 3 implementations of `rhea_search`, `mcts_uct` (with Progressive Widening & 2-player `turn_fn`), `regret_matching`, `duct_search`, `late_acceptance_hill_climbing`, `tabu_search`, `large_neighborhood_search`, `chokudai_search`, and offline `spsa_optimize`.
- [`cpp_advanced_algorithms.hpp`](cpp_advanced_algorithms.hpp) — Portable C++17 single-header library (`namespace cg`, standard C++17 headers only) providing `XorShift64`, bitboard helpers (`popcount64`, `ctz64`, `pop_lsb`), `cg::DeadlineGuard`, `Zobrist64`, `TranspositionTable`, `alpha_beta_id`, `rhea_search`, `mcts_uct`, `duct_search`, `regret_matching`, `late_acceptance_hill_climbing`, `tabu_search`, `large_neighborhood_search`, and `chokudai_search`.

> **C++17 Single-File Inline-Paste Rule:** CodinGame submissions are single-file—**never** `#include "cpp_advanced_algorithms.hpp"` in a submitted `.cpp` file. Copy-paste only the needed `namespace cg` components inline into your `bot.cpp`/`opt.cpp`, and qualify `cg::DeadlineGuard` (avoid `using namespace cg;` at file scope so it does not collide with `cpp_bot_template.md`/`cpp_opt_template.md`'s global `DeadlineGuard`).

---

## Choosing Python 3 vs C++17 in a 6–7h Contest

In a 6–7 hour qualifier, **time-to-bug-free-submission** often dominates raw CPU speed—until search depth or simulation count becomes the bottleneck.

| Criterion | Choose **Python 3** (`bot_template.py`) | Choose **C++17** (`cpp_bot_template.md`) |
| :--- | :--- | :--- |
| **Iteration speed** | Fastest prototyping, zero compile cycle, clean debugging | Slower initial setup, manual memory/type care |
| **Sweet-spot algorithms** | Heuristics, BFS/Dijkstra on `<= 600` cells, Voronoi, Hungarian (`n <= 25`), Dinic, shallow Beam (`W <= 30`) | `50,000+` MCTS/SA rollouts per `40 ms`, deep Iterative-Deepening Alpha-Beta, bitboards, heavy 2D continuous physics |
| **Per-turn node budget (`40 ms`)** | `~500–3,000` lightweight simulations | `~50,000–300,000+` bitboard/undo-move simulations |
| **Bug risk under pressure** | Low (no UB, bounds checks, easy `deepcopy`/tuple snapshots) | Higher (uninitialized arrays, signed/unsigned overflow, segfaults) |

### Practical Rule of Thumb
1. **Default to Python 3** for grid/graph economy, squad assignment, and tactical heuristic games where `O(V + E)` + Hungarian + 1–2 ply lookahead finishes in `< 10 ms`.
2. **Switch to C++17** (either from Turn 0 or once rules are verified) if the game is continuous-physics trajectory search (*Mad Pod Racing*, *Fantastic Bits*) or dense board adversarial search (*Ataxx*, *Shobu*, *Ultimate Tic-Tac-Toe*) where `10x–50x` more rollouts directly converts into TrueSkill Elo.
3. **Never rewrite mid-contest without a frozen working bot:** keep your strongest Python submission live on the ladder while building/verifying the C++ port locally.

---

## Contest-Day Usage

1. **Bootstrap your bot or solver (Minutes 0–15):**
   - Copy [`bot_template.py`](bot_template.py) / [`opt_template.py`](opt_template.py) (or the C++17 block in [`cpp_bot_template.md`](cpp_bot_template.md) / [`cpp_opt_template.md`](cpp_opt_template.md)) into your working file.
   - Implement `parse_init()` and `parse_turn()` to match the game's `--stub` exactly, keeping a safe fallback (`"WAIT"` or valid baseline move) before any search loop.
2. **Drop in verified algorithms as needed:**
   - Copy only the needed functions from [`algorithms_snippets.py`](algorithms_snippets.py) or [`advanced_algorithms.py`](advanced_algorithms.py) directly into your single-file Python submission (CodinGame submissions are single-file).
   - For C++17 submissions, **NEVER** `#include "cpp_advanced_algorithms.hpp"` on CodinGame—copy-paste only the needed `namespace cg` structs/functions inline into your single-file `bot.cpp` / `opt.cpp`. Because `cpp_bot_template.md` and `cpp_opt_template.md` define a global `DeadlineGuard`, **do NOT write `using namespace cg;`** at global scope; always qualify `cg::DeadlineGuard` (or remove the global `DeadlineGuard` and use `cg::DeadlineGuard` everywhere).
   - Run `python -B knowledge_base/templates/algorithms_snippets.py` and `python -B knowledge_base/templates/advanced_algorithms.py` after any local tweak to verify self-tests still pass.
3. **Verify latency and optimization scores before every submit:**
   - Capture turn-1 and mid-game `stdin` snapshots and gate Bot Programming bots with [`../tools/local_arena.py`](../tools/local_arena.py) (`bench --mode step`) against `40 ms` budgets.
   - Gate Optimization Challenge solvers across a multi-case suite with [`../tools/opt_bench.py`](../tools/opt_bench.py).
   - Review [`../concepts/02_simulation_speed_and_time_budget.md`](../concepts/02_simulation_speed_and_time_budget.md) before optimizing hot loops.
