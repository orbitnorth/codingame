# Technique 9 — Metaheuristics: LAHC, Tabu Search, LNS/ALNS, Chokudai & Exact Hybrids

> *"In a 3-hour Optimization Semi-Final, you rarely have time to hand-tune a fragile Simulated Annealing cooling schedule across unknown hidden validators. Use LAHC for parameter-free local search, LNS to jump across structural basins, and Chokudai Search for anytime constructive trees."*

This guide extends [Technique 4 — Simulated Annealing & Genetic Algorithms](04_simulated_annealing_and_genetic_algos.md) with Tier-1 Optimization Challenge and Bot Programming search methods, all implemented in [`advanced_algorithms.py`](../templates/advanced_algorithms.py) and [`cpp_advanced_algorithms.hpp`](../templates/cpp_advanced_algorithms.hpp).

---

## 1. Late Acceptance Hill Climbing (LAHC)

Simulated Annealing (`t0`, `t1` cooling schedules) breaks when objective scales vary wildly between small (`N=10`) and large (`N=100`) hidden validators. **LAHC** (Burke & Bykov; extended as DLAS in [arXiv:1806.09328](https://arxiv.org/abs/1806.09328)) replaces temperature schedules with a single circular history array `H[0..L-1]` initialized to `score(init_sol)`:

- **Acceptance Rule (Maximizing):** Accept candidate `cand` if `score(cand) >= score(curr)` **or** `score(cand) >= H[iters % L]` (flip `<=` when minimizing).
- **Update:** Set `H[iters % L] = score(curr)` (or `score(cand)` after updating `curr`), and track global `best`.
- **Why it dominates in 3h contests:**
  - **Zero scale sensitivity:** Multiplying the score function by `1,000x` changes nothing because LAHC compares scores directly against past scores!
  - **Single knob `history_len` (`L`):** Pick `L = 50..200` for fast `50–500 ms` runs, or `L = 200..500` for `1s–5s` one-shot optimization.
- **Ready-to-Use Symbols:**
  - Python 3: `late_acceptance_hill_climbing(init_sol, score_fn, mutate_fn, deadline, history_len=50, maximize=True, seed=None, rng=None)`
  - C++17: `cg::late_acceptance_hill_climbing(init_sol, score_fn, mutate_fn, guard, history_len = 50, maximize = true, seed = 42)` → `cg::OptResult<Sol>`

---

## 2. Tabu Search (Short-Term Memory + Aspiration)

When the neighborhood of a solution is small and enumerable (`|N(s)| <= 200`, e.g., swapping 2 items, flipping 1 bit/edge, reassigning 1 worker), Hill Climbing cycles immediately between two neighbors. **Tabu Search** prevents cycling:

1. **Exhaustive (or sampled) best-neighbor move:** Evaluate `neighbors_fn(curr)` yielding `(move_key, neighbor_sol)` pairs.
2. **Tabu Tenure (`tenure = 7..15`):** Forbid any `move_key` that was applied within the last `tenure` iterations (forcing exploration of new basins even if the best non-tabu neighbor worsens `curr`).
3. **Aspiration Criterion:** Override the tabu restriction **if** `cand` strictly beats the all-time `best_score` (`cand_score > best_score` when maximizing).
- **Ready-to-Use Symbols:**
  - Python 3: `tabu_search(init_sol, score_fn, neighbors_fn, deadline, tenure=7, maximize=True)`
  - C++17: `cg::tabu_search(init_sol, score_fn, neighbors_fn, guard, tenure = 7, maximize = true)` → `cg::OptResult<Sol>`

---

## 3. Large Neighborhood Search (LNS / Ruin-and-Recreate / ALNS)

Single-move local search (1-swap, 2-opt) stalls whenever escaping a local optimum requires moving 4–15 coupled elements simultaneously (e.g., routing, scheduling, bin packing, grid placement). **LNS** (and **ALNS**, cf. [`N-Wouda/ALNS`](https://github.com/N-Wouda/ALNS)) escapes deep basins in one step:

1. **Ruin (Destroy `k` elements, `10%–35%` of solution):**
   - *Random removal:* Fast diversity.
   - *Worst-cost removal:* Drop the `k` elements contributing highest penalty / lowest efficiency.
   - *Spatially/cluster removal:* Drop `k` nearby items in 2D space or time window so the repair solver can re-pack the entire neighborhood cleanly.
2. **Recreate (Repair):** Reinsert removed elements using a fast greedy insertion, **regret-2** heuristic (insert the item with largest gap between best and 2nd-best insertion slot first), or short local Branch-and-Bound.
3. **Adaptive Operator Weights (ALNS):** Keep weights `w_op` across 2–3 destroy + 2 repair heuristics; select operators by roulette wheel and boost weights whenever an operator improves `best_score` (or `curr_score`).
- **Ready-to-Use Symbols:**
  - Python 3: `large_neighborhood_search(init_sol, score_fn, ruin_fn, repair_fn, deadline, maximize=True, accept_worse_prob=0.0, seed=None, rng=None)`
  - C++17: `cg::large_neighborhood_search(init_sol, score_fn, ruin_fn, repair_fn, guard, maximize = true, accept_worse_prob = 0.0, seed = 42)` → `cg::OptResult<Sol>`

---

## 4. Chokudai Search (Anytime Multi-Depth Beam Search)

Standard [Beam Search](02_beam_search_and_minimax.md) commits to one fixed `beam_width` `W` up front: too small misses the optimum; too large times out before reaching depth `D` on large hidden validators. **Chokudai Search** (Naohiro Takahashi, [Chokudai Search Slides](https://www.slideshare.net/chokudai/chokudai-search-23234124)) turns Beam Search into an **anytime algorithm**:

- Maintain one max-priority queue (heap) `beam[d]` per depth `d = 0..max_depth - 1`, pushing `root` into `beam[0]`.
- In cyclic passes until `DeadlineGuard` expires:
  - For `d = 0..max_depth - 1`: pop up to `beam_width` (typically `1` to `4`) highest-scoring states from `beam[d]`, expand their children via `expand_fn(state)`, deduplicate via `state_key` (optional), and push children into `beam[d + 1]`.
- **Result:** The first pass reaches depth `max_depth` in milliseconds (guaranteed valid full plan!); every remaining millisecond widens all depths smoothly, balancing exploration and exploitation without guessing `W`.
- **Ready-to-Use Symbols:**
  - Python 3: `chokudai_search(root, expand_fn, eval_fn, max_depth, deadline, beam_width=4, state_key=None)`
  - C++17: `cg::chokudai_search(root, expand_fn, eval_fn, max_depth, guard, beam_width = 4)` → `std::vector<Action>`

---

## 5. Exact & Hybrid Solvers (Branch-and-Bound, IDA*, Offline CP-SAT)

### In-Submission Anytime Exact Search
- **Branch-and-Bound (BnB):** Maintain `best_sol` / `best_cost` (seeded by greedy/LAHC first!), compute a fast admissible bound `bound(partial_state)` at each node, and prune immediately whenever `bound(partial_state)` cannot beat `best_cost`. Always check `DeadlineGuard.check(iters)` so large hidden validators still return the incumbent instead of timing out.
- **IDA\* (Iterative Deepening A\*):** Uses `O(depth)` memory (zero open-list heap explosion) for deterministic shortest-plan puzzles with a consistent/admissible heuristic `h(s)` (e.g., sliding/routing/state-space planning).

### Offline MIP / CP-SAT (`OR-Tools` / `scipy.optimize.milp`) — Local Tooling Only!
> **Sandbox Constraint Warning:** CodinGame runs submissions in standard Python 3 / C++17 runtimes **without** third-party packages like `ortools` or `scipy`. Never import `ortools` in submitted code!

Instead, use [Google OR-Tools CP-SAT](https://developers.google.com/optimization/cp/cp_solver) (`pip install ortools`) **locally on your workstation** during Semi-Final Optimization (`opt_bench.py`) as an **offline oracle**:
1. **Measure Optimality Gap:** Solve IDE testcases (and small/medium synthetic cases) to proven optimality locally with CP-SAT in seconds; compare against your anytime solver's `BENCH_SCORE` to know immediately whether further search tuning can gain `+1%` or `+30%`.
2. **Discover Structural Invariants:** Inspecting CP-SAT optimal solutions often reveals non-obvious patterns (e.g., batching deliveries, holding a resource for combos) that you can encode directly into your constructive heuristic or LNS repair operator.

---

## 6. Choosing the Right Optimization Stack & C++17 Paste Rule

| Problem Structure | Primary Solver Stack | Template Entry Point |
|---|---|---|
| Permutation / routing / scheduling (`one_shot`) | Greedy constructive + **LAHC** / **LNS** (`opt_bench.py` verified) | [`opt_template.py`](../templates/opt_template.py) (`MODE="one_shot"`) / [`cpp_opt_template.md`](../templates/cpp_opt_template.md) |
| Small-neighborhood combinatorial assignment | **Tabu Search** or **LAHC** + $O(1)$ delta eval | Same as above |
| Deterministic step-by-step grid/board puzzle (`SameGame`-like) | Turn-1 **Chokudai Search** (`state_key` dedup) + playback | `MODE="multi_turn"` with Turn-1 `850 ms` plan |
| Stochastic / large multi-step (`Code vs Zombies`-like) | **RHEA** (`shift_prev`) or **Light-Playout MCTS** | [`Technique 8`](08_rhea_and_advanced_mcts.md) + `opt_template.py` |

> **C++17 Single-File Inline-Paste Rule:** Never `#include "cpp_advanced_algorithms.hpp"` in a CodinGame submission. Copy-paste only the required `namespace cg` algorithms inline into your `cpp_opt_template.md` / `cpp_bot_template.md` file, and always qualify `cg::DeadlineGuard`, `cg::late_acceptance_hill_climbing`, `cg::tabu_search`, `cg::large_neighborhood_search`, and `cg::chokudai_search` (never `using namespace cg;` at global scope) to avoid colliding with the template's global `DeadlineGuard`.

---

## Related Guides & Tools
- [Concept 7 — Optimization Challenge Playbook](../concepts/07_optimization_challenge_playbook.md)
- [Technique 4 — Simulated Annealing & Genetic Algorithms](04_simulated_annealing_and_genetic_algos.md)
- [Python Implementations (`advanced_algorithms.py`)](../templates/advanced_algorithms.py)
- [C++17 Implementations (`cpp_advanced_algorithms.hpp`)](../templates/cpp_advanced_algorithms.hpp)
- [Local Multi-Case Bench (`opt_bench.py`)](../tools/opt_bench.py)
