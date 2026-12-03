# Technique 10 — Fast State Representation, Bitboards & Automated Tuning

> *"Speed is an indirect multiplier: 10x faster simulation gives your search 1–2 extra plies or 10x more rollouts inside `40 ms`, while automated tuning converts those rollouts into TrueSkill Elo without guesswork."*

For foundational `50 ms` deadline margins, batch clock-checking (`iters & 63`), `deepcopy` avoidance, and basic Zobrist/ID-Alpha-Beta theory, cross-link [Concept 2](../concepts/02_simulation_speed_and_time_budget.md) and [Technique 6](06_iterative_deepening_zobrist_and_bitboards.md) rather than duplicating them here. This guide focuses on concrete C++17 & Python 3 high-throughput patterns and automated offline tuning/arena pipelines.

---

## 1. High-Throughput State Representation (C++17 & Python 3)

### 1.1 C++17: Cache Locality, Fixed Pools & Portable Bitboards
Every `std::vector` heap allocation inside a `40 ms` search loop costs allocator locks and cache misses. In [`cpp_advanced_algorithms.hpp`](../templates/cpp_advanced_algorithms.hpp), all building blocks run over flat memory and portable intrinsics:

1. **Flat 1D Arrays & Struct-of-Arrays (SoA):**
   - Store a `W × H` grid as a single `std::array<uint8_t, MAX_CELLS>` indexed by `y * W + x` (never `std::vector<std::vector<Cell>>`).
   - Store unit attributes as parallel `std::array<int16_t, MAX_UNITS>` (`ux`, `uy`, `uhp`, `ucd`) instead of an array of bloated structs when scanning single fields across units.
2. **Portable `uint64_t` Bitboards (MSVC + GCC/Clang):**
   - Grids with `<= 64` cells fit in a single `uint64_t` (or `std::array<uint64_t, 4>` up to `16×16`).
   - Use the cross-compiler helpers in `namespace cg` (`cpp_advanced_algorithms.hpp`), which automatically bridge MSVC `<intrin.h>` (`__popcnt64`, `_BitScanForward64`) and GCC/Clang (`__builtin_popcountll`, `__builtin_ctzll`) with zero `/W4` or `-Wall -Wextra` warnings:
     - `cg::popcount64(uint64_t x)` — count set bits / mobility / territory in 1 instruction.
     - `cg::ctz64(uint64_t x)` — index of lowest set bit.
     - `cg::pop_lsb(uint64_t& x)` — extract lowest set bit index and clear it (`x &= x - 1`) in one step.
   - Reference [Chess Programming Wiki — Bitboards](https://www.chessprogramming.org/Bitboards) for edge-masking (`~FILE_A`, `~FILE_H`) on directional bit-shifts.
3. **Fast Deterministic PRNG (`cg::XorShift64`):**
   - Never use `std::mt19937` inside tight rollout constructors (`2.5 KB` state); `cg::XorShift64` is a single `uint64_t` (`next_u64()`, `next_int(bound)`, `next_double()`) and seeds cleanly via SplitMix64 mixing.
4. **Runnable ID-Alpha-Beta + Fixed-Size TT (`cg::alpha_beta_id`):**
   - Combine `cg::Zobrist64`, `cg::TranspositionTable` (power-of-2 bitmask indexing, `TTFlag::EXACT / LOWER / UPPER`), and `cg::alpha_beta_id(max_depth, guard, search_at_depth)` which discards incomplete depths cleanly when `guard.expired()` trips.

### 1.2 Python 3: Zero-Allocation Hot Loops
When staying in Python 3 (`bot_template.py` / `opt_template.py`):
- **Arbitrary-precision `int` bitmasks:** Even a `15×15 = 225`-cell grid fits in a single Python `int`! `mask.bit_count()` (Python 3.10+) runs in C at ~10x the speed of a Python `set[tuple[int, int]]`, and `(mask & -mask).bit_length() - 1` iterates set bits without allocating tuples.
- **`__slots__` / `bytearray` / `list[int]`:** If you use state objects, add `__slots__` (saves dict allocation per node); even better, store grids in a `bytearray(W * H)` (`bytearray.copy()` is a single C `memcpy`!) and flat `list[int]`.
- **Local variable binding:** Inside tight loops (`5,000+` iterations), bind globals/methods locally (`popcount = int.bit_count`, `perf = time.perf_counter`).

> **C++17 Single-File Inline-Paste & `cg::DeadlineGuard` Warning:** CodinGame submissions are single-file—never `#include "cpp_advanced_algorithms.hpp"`. Copy-paste only the needed `namespace cg` components inline into your `cpp_bot_template.md` / `cpp_opt_template.md` file, and qualify `cg::DeadlineGuard` explicitly (never add `using namespace cg;` globally) so it does not collide with the template's global `DeadlineGuard`.

---

## 2. Automated Hyperparameter Tuning (Inside 3–6 Hours)

Hand-tuning 8 evaluation weights (`w_territory`, `w_aggression`, `w_economy`, ...) via gut feel across noisy games wastes hours and overfits to 1 opponent.

| Tuner | Evaluations / Step | Best Use Case in ODC 2026 | Reference / Symbol |
|---|---|---|---|
| **SPSA** | **2 evals** per step (independent of dimension $d$!) | **Live 3–6h contest tuning** of `5–20` continuous weights in Bot or Optimization solvers | `spsa_optimize` in [`advanced_algorithms.py`](../templates/advanced_algorithms.py) ([JHU/APL SPSA](https://www.jhuapl.edu/spsa/)) |
| **Optuna (TPE)** | Sequential / parallel trials | **Pre-contest / multi-core offline tuning** mixing discrete + continuous parameters (e.g., `history_len`, `pw_c`, `eval` weights) | [`optuna/optuna`](https://github.com/optuna/optuna) |
| **CMA-ES (`pycma`)** | $\lambda \approx 4 + \lfloor 3 \ln d \rfloor$ per gen | Correlated continuous physics/eval weights on deterministic `opt_bench.py` suites | [`CMA-ES/pycma`](https://github.com/CMA-ES/pycma) |
| **CLOP** | Adaptive local quadratic regression | Noisy binary (`win`/`loss`) game-playing parameters over hundreds of local arena matches | [`remi-coulom.fr/CLOP`](https://www.remi-coulom.fr/CLOP/) |

### Using `spsa_optimize` Safely During a Contest
1. **Common Random Numbers (CRN):** Evaluate `+delta` and `-delta` perturbations (`theta + c_k * delta`, `theta - c_k * delta`) on the **exact same fixed seed suite** (`10–20` testcases in `opt_bench.py`, or paired mirrored seats `P0` + `P1` in your local simulator) to slash gradient variance.
2. **Keep `spsa_optimize` offline:** `spsa_optimize` lives intentionally in Python [`advanced_algorithms.py`](../templates/advanced_algorithms.py) only (omitted from `cpp_advanced_algorithms.hpp`) because weight tuning runs on your workstation against your compiled C++ or Python binary—never inside the `50 ms` submitted bot!
3. **Hold-out Validation:** After SPSA finishes, verify the resulting parameter vector on **unseen** seeds before submitting.

---

## 3. Local Arena Matchmaking & Statistical Stopping Rules

### 3.1 Local Multi-Bot Arena Tools
Complementary to [`local_arena.py`](../tools/local_arena.py) (single-bot `stdin`-fixture `bench` + Wilson CI `stats`) and [`opt_bench.py`](../tools/opt_bench.py) (Optimization multi-case `BENCH_SCORE` diffing):
- **`cg-brutaltester` / `new-cg-brutaltester`:** Runs parallel matches against CodinGame's official Java referees (or any referee jar/binary obeying the CodinGame protocol) with seat-swapping across random seeds (`dreignier/cg-brutaltester`, `Akadine/new-cg-brutaltester`).
- **`psyleague`:** Lightweight CLI local league (`pip install psyleague`) supporting N-player matches, persistent versioned leaderboards, and TrueSkill/Elo tracking across bot revisions (`FakePsyho/psyleague`).

### 3.2 Wilson Score CI vs. SPRT (When to Ship)
1. **Fixed-Sample Gate (`local_arena.py stats`):** Feed `(W, L, D)` from `N >= 30..50` paired seat-swapped games into `python -B knowledge_base/tools/local_arena.py stats --wins W --losses L --draws D`. Ship only when the 95% Wilson lower bound clears `0.50` (`SHIP`).
2. **Sequential Probability Ratio Test (SPRT):** Used by `fastchess` ([Disservin/fastchess](https://github.com/Disservin/fastchess); [SPRT spec](https://www.chessprogramming.org/Sequential_Probability_Ratio_Test)) to stop A/B matches early:
   - Define `H0: elo = 0`, `H1: elo = +15` (or `+20`), error tolerances `alpha = 0.05`, `beta = 0.05`.
   - After each paired match, update the Log-Likelihood Ratio `LLR`; accept immediately if `LLR >= ln((1 - beta) / alpha)` (`~2.94`) or reject immediately if `LLR <= ln(beta / (1 - alpha))` (`~-2.94`).
   - **Rule of Thumb:** SPRT cuts wasted local evaluation games by **40–60%** when tuning patches back-to-back during a 6-hour contest.

---

## Related Guides & Tools
- [Concept 2 — Simulation Speed, `50 ms` Budgets & Time Management](../concepts/02_simulation_speed_and_time_budget.md)
- [Concept 6 — Agentic Bot-Solving & Optimization Workflow](../concepts/06_agentic_bot_solving_workflow.md)
- [Technique 6 — Iterative Deepening, Zobrist Hashing & Bitboards](06_iterative_deepening_zobrist_and_bitboards.md)
- [C++17 Advanced Algorithms (`cpp_advanced_algorithms.hpp`)](../templates/cpp_advanced_algorithms.hpp)
- [Python Advanced Algorithms (`advanced_algorithms.py`)](../templates/advanced_algorithms.py)
- [Local Arena (`local_arena.py`)](../tools/local_arena.py) & [Optimization Bench (`opt_bench.py`)](../tools/opt_bench.py)
