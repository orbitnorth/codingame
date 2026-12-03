# Concept 7 — Optimization Challenge Playbook (ODC Semi-Finals)

> *"In Optimization Challenges, passing 100% of hidden validators cleanly is Tier-1; squeezing resource efficiency is Tier-2. Never sacrifice Tier-1 completion for fragile micro-optimizations."*

Dedicated playbook for **ODC Champions 2026 Stage 3 — Semi-finals (3 hours, 13:00–16:00 GMT+1)** and CodinGame Optimization puzzles.

---

## 1. ODC Stage 3 Rules & Scoring Priority

Per the Official ODC Champions 2026 Rulebook (summarized in `ODC_CHAMPIONS_2026.md`):
1. **Strict Ranking Tie-Break Order:**
   1. **Test completion rate** (*taux de complétion des tests*) — solving all hidden validators dominates everything.
   2. **Optimization of requested resources** (*optimisation des ressources demandées*) — e.g., minimum moves/fuel/time/code-ops or maximum score.
   3. **Submission timestamp** (*heure de la soumission*) — earlier valid best submission wins exact ties.
2. **Score-Guarded Overwrite:** Unlike Bot Programming (which unconditionally overwrites), Optimization submissions overwrite the team's active entry **only if the new submission achieves a strictly better validator score** (`l'ancien code sera écrasé si le nouveau code obtient un meilleur score`). You can therefore submit safe incremental milestones without risking your current high-water mark—though single-submitter coordination is still recommended.

---

## 2. CodinGame Optimization API & Testing Semantics

Optimization rounds differ fundamentally from Bot Programming in `cg_cli.py` and `cg/client.py`:

| Aspect | Bot Programming | Optimization Challenge / Puzzle |
|---|---|---|
| **Opponents / Battles** | Multi-agent `battles`, `opponents`, `game <id>`, `--replay` | **No opponents, no `battles`, no `game <id>`, and no hidden-validator replays** |
| **Test Execution** | `cg_cli.py test ... --opponents boss` | `cg_cli.py test <kind> <id> <file> --testcase <index>` (indexes from `info` `testcases` array) |
| **Submission Evaluation** | Asynchronous TrueSkill matches (`percentage` → 100%) | Runs against **hidden validators** (`in_progress: true` → `false`); read `score`, `rank`, `criteria`, `criteria_score` via `progress` |
| **IDE Overwrite Flags** | `--show-in-ide`, `--overwrite-ide-code`, `--overwrite-ide-params` | Only `--overwrite-ide-code` applies (no `--opponents`, `--replay`, `--show-in-ide`, or `--overwrite-ide-params`) |

### Crucial Operational Checks at Minute 0
1. **Confirm `challenge` vs `puzzle` via the IDE Agent button:** Click the **Agent** button above the challenge editor at round start to verify whether ODC Stage 3 uses `challenge <public_id>` or `puzzle <pretty_id>` with `cg_cli.py`.
2. **Inspect available testcases:**
   ```sh
   python cg_cli.py info <kind> <id>
   python cg_cli.py info <kind> <id> --stub
   python cg_cli.py test <kind> <id> solver.py --testcase 0 --log-out tc0.log
   ```
3. **Know the two `test` execution modes** (per `.agents/skills/codingame/SKILL.md` §5):
   - **Game-loop optimization** (e.g., *Mars Lander*, *Code vs Zombies*): returns `test_game_id` and full frame-by-frame text `log` containing your `stderr`.
   - **Synchronous output-comparison optimization** (e.g., static routing/scheduling/packing): runs synchronously and returns JSON immediately (`{status: "done", testcase, success, found, expected, error, timeout}`) **without** a `log` field. Do not run two simultaneously (`409 test-game-running`).
4. **Poll `progress` respectfully:** After `cg_cli.py submit`, poll `cg_cli.py progress <kind> <id>` every `15–30s` until `in_progress == false` (respecting `requests_1m` quotas), then log `score`, `rank`, `criteria`, and `criteria_score`.

---

## 3. Minute-0 Classification: One-Shot vs. Multi-Turn

Start immediately from [`opt_template.py`](../templates/opt_template.py) (Python 3) or [`cpp_opt_template.md`](../templates/cpp_opt_template.md) (C++17), selecting `MODE`:

1. **`MODE = "one_shot"` (Static / Offline-Style Optimization):**
   - You read the full problem instance once from `stdin` and output the complete solution (e.g., permutation, path, schedule, command string) in a single turn within `1s–10s` (`TOTAL_BUDGET_S = 0.85` default for `1s`, adjust to `0.85 * limit`).
   - **Best solvers:** Fast constructive heuristic (greedy + regret/insertion) followed by anytime local search (`late_acceptance_hill_climbing`, `tabu_search`, `large_neighborhood_search`, Simulated Annealing) or `chokudai_search` (in [`advanced_algorithms.py`](../templates/advanced_algorithms.py) / [`cpp_advanced_algorithms.hpp`](../templates/cpp_advanced_algorithms.hpp)).
2. **`MODE = "multi_turn"` (Interactive / Step-by-Step Optimization):**
   - Game-loop I/O (`FIRST_TURN_BUDGET_S = 0.85`, `TURN_BUDGET_S = 0.040` for `50 ms` turns, or `0.085` for `100 ms` turns), passing `first_line` into `parse_turn(state, first_line)` identically to `bot_template.py`.
   - **Key Trick — Turn-1 Full-Plan Precomputation:** If the environment is **deterministic** (no hidden stochastic spawns), compute the entire multi-turn trajectory on Turn 1 inside `850 ms` (using Beam/Chokudai Search, RHEA, or LNS) and play back the stored plan in `< 1 ms` per turn on Turns `2..T`, optionally re-optimizing the suffix if spare per-turn budget remains!
   - If stochastic or large-state, run `rhea_search` (`shift_prev` warm start), `mcts_uct`, or rolling Beam Search per turn.

---

## 4. Local Multi-Case Benchmarking (`opt_bench.py`)

Because CodinGame hides validator replays and only exposes a handful of IDE testcases via `--testcase`, build a local benchmark suite immediately by saving captured `stdin` inputs (and generating synthetic stress cases matching statement upper bounds):

```sh
# Evaluate Python solver locally across all cases in cases/
python -B knowledge_base/tools/opt_bench.py \
  --cmd "python -B my_solver.py" \
  --cases "cases/*.txt" \
  --objective minimize \
  --timeout-ms 2000 \
  --save-json baseline.json \
  --verbose
```

- **Strict `BENCH_SCORE` Contract:** In `opt_template.py`, `emit_local_score(score, enabled=...)` activates when `CG_LOCAL_BENCH=1` (or an explicit flag), printing `BENCH_SCORE: <score>` to `stderr` while leaving `stdout` pure for CodinGame. In `cpp_opt_template.md`, gate `BENCH_SCORE: <score>` behind `#ifdef LOCAL_BENCH` or `std::getenv("CG_LOCAL_BENCH")` so release builds still benchmark cleanly.
- **`opt_bench.py` Regression Gate:** Pass `--baseline-json baseline.json` on every iteration to inspect `IMPROVED` / `REGRESSED` / `TIE` / `BROKEN` per case and guarantee `passed == total` (Tier-1 completion rate `100%`) before spending a `submit`.

> **C++ Single-File & `cg::DeadlineGuard` Reminder:** Never `#include "cpp_advanced_algorithms.hpp"` in a CodinGame submission—paste needed `namespace cg` algorithms inline into your single-file `cpp_opt_template.md` code, and explicitly qualify `cg::DeadlineGuard` (do not put `using namespace cg;` at global scope) so it never collides with the template's global `DeadlineGuard`.

---

## 5. 3-Hour Semi-Final Sprint Timeline (`13:00–16:00 GMT+1`)

| Window | Milestone | Concrete Deliverables & Exit Gate |
|---|---|---|
| **0:00 – 0:20** | **Ingest, Classify & Submit #1** | Confirm `challenge`/`puzzle` ID via **Agent** button; pull `--stub` and `testcases`. Write `parse_init`/`parse_turn` + valid constructive baseline (greedy / nearest-neighbor / legal path). Pass all `testcases` via `--testcase` + `opt_bench.py` (`100%` completion) → **Submit #1** immediately for early timestamp & baseline score. |
| **0:20 – 1:15** | **Delta Eval + Anytime Search** | Build exact `score_fn` + $O(1)$ or incremental delta evaluator. Add anytime **LAHC** (`late_acceptance_hill_climbing`), **SA**, **Tabu**, or **Chokudai Search** (`chokudai_search`) under `DeadlineGuard`. Verify `+X%` gain on `opt_bench.py` (`--baseline-json`) → **Submit #2**. |
| **1:15 – 2:30** | **LNS / Operators / Subproblem Exactness** | Add problem-specific neighborhood moves (2-opt/swap/relocate/block-shift), **LNS Ruin-and-Recreate** (`large_neighborhood_search`), or Turn-1 full-plan search. If helpful offline, prototype exact small-case optimal bounds with **OR-Tools CP-SAT** locally to measure how close your heuristic is to true optimum! |
| **2:30 – 3:00** | **Hidden-Validator Hardening** | Stress-test `opt_bench.py` on **worst-case max-$N$ synthetic inputs** (`timeout-ms` margin `<= 80%` of limit, zero empty-input or degenerate-case crashes). Tune final parameters (`spsa_optimize`), run all IDE `--testcase` indices, and push final verified **Submit**. |

---

## 6. Optimization-Specific Pitfalls & Fast Fixes

1. **Failing 1 hidden validator destroys Tier-1 rank:** A clever heuristic that improves average score by 15% but crashes or violates a constraint on 1 corner case drops you behind every brute-force baseline that finishes 100% of validators. Always run a post-search **feasibility assertion + fallback revert** before printing `stdout`.
2. **Overfitting to 3 IDE testcases:** IDE testcases are often small or structured differently from hidden validators. Always include randomized small, medium, sparse, dense, and maximum-constraint synthetic inputs in `cases/`.
3. **Non-anytime exact search timing out on large validators:** Branch-and-Bound, DFS, or DP that finishes in `20 ms` on IDE testcase 0 (`N=12`) can hang past `5000 ms` on hidden validator 7 (`N=80`). Always seed `best` with a constructive heuristic first and break cleanly via `DeadlineGuard.check(...)`.
4. **Ignoring deterministic vs. time-seeded PRNG trade-offs:** Using a fixed seed (`seed=42`) makes `opt_bench.py` A/B diffs reproducible; avoid `random.seed(time.time())` until debugging is done, and never trust a single random run on noisy metaheuristics without testing across multiple seeds.
5. **Forgetting `Objective` direction in `opt_bench.py`:** Always pass `--objective minimize` for cost/distance/instruction-count puzzles and `--objective maximize` for score puzzles; `opt_bench.py` rejects mismatched `--baseline-json` objectives with exit code `2`.

---

## Related Guides
- [Concept 6 — Agentic Bot-Solving & Optimization Workflow](06_agentic_bot_solving_workflow.md)
- [Technique 8 — RHEA & Advanced MCTS](../techniques/08_rhea_and_advanced_mcts.md)
- [Technique 9 — Metaheuristics: LAHC, Tabu, LNS & Chokudai Search](../techniques/09_metaheuristics_lns_lahc_chokudai.md)
- [Templates: `opt_template.py` & `cpp_opt_template.md`](../templates/README.md)
- [Tool: `opt_bench.py`](../tools/README.md)
