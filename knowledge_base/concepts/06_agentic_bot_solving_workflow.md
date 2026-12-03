# Concept 6 — Agentic Bot-Solving & Optimization Workflow

> *"In an AI-augmented 3–7 hour contest, the bottleneck is rarely typing speed—it is simulator fidelity, statistical gating, and disciplined feedback loops."*

ODC Champions 2026 Rulebook Section 5 explicitly authorizes LLMs and agentic participation via CodinGame's API for **Bot Programming** (Qualifiers & Grand Final) and **Optimization** (Semi-finals), while keeping **Coding Escape** (Quarter-finals) strictly human-only (`arcade: true`). For exact `cg_cli.py` flags, API quotas, `MESSAGE` tag syntax, and the 6–7h live timeline tables, refer to [Concept 4](04_cg_cli_workflow_and_debugging.md) and [Concept 5](05_live_contest_checklist_and_pitfalls.md) rather than duplicating them here.

---

## End-to-End Agentic Solving Loop (Phases 0–5)

```text
Phase 0: Ingest & Classify  -->  Phase 1: Crash-Proof Baseline  -->  Phase 2: Differential Sim Check
                                                                              |
Phase 5: Ranked Telemetry   <--  Phase 4: Fast Auto-Tuning      <--  Phase 3: Local Arena & CI Gate
```

### Phase 0 — Spec, Stub & Sub-Format Ingestion
1. **Verify exact IDs and round mode first:**
   - Open the CodinGame challenge IDE and inspect the **Agent** button above the editor to confirm whether the round runs under `challenge <public_id>` or `puzzle <pretty_id>` (critical for Stage 3 Optimization).
   - Pull the full statement, language IDs, `--stub`, `--limits`, and (for Bot Programming) `--opponents` via `cg_cli.py info` (see [Concept 4](04_cg_cli_workflow_and_debugging.md)).
2. **Classify the problem within 5 minutes:**
   - **Bot Programming:** Map to [Archetypes 01–05](../archetypes/05_simultaneous_turn_and_tactical_duels.md) and select `bot_template.py` or `cpp_bot_template.md`.
   - **Optimization:** Classify into **One-Shot Static** (`MODE = "one_shot"`) vs **Multi-Turn Interactive** (`MODE = "multi_turn"`) per [Concept 7](07_optimization_challenge_playbook.md), starting from `opt_template.py` or `cpp_opt_template.md`.
3. **Extract exact referee edge cases before coding:** List action count per turn, tie-break formulas, rounding rules (`floor` vs `round` vs `trunc`), Simultaneous vs Alternating resolution order, and turn-1 vs turn-N time limits.

### Phase 1 — Crash-Proof Legal Baseline & Turn-1 Skeleton
1. **Mirror `--stub` parsing verbatim:** Keep `parse_init()` and `parse_turn(state, first_line)` unconditional so every `stdin` line is consumed even before search logic runs.
2. **Enforce Fallback-First:** Compute a guaranteed legal, zero-allocation greedy/safe command before starting any search or `DeadlineGuard` loop.
3. **Run 1 smoke `cg_cli.py test` immediately:** Confirm zero `-1` crashes, exact line counts, and clean `stdout`/`stderr` separation, then ship **Submission #1** early (minutes 20–45) to enter the TrueSkill / validator pipeline.

### Phase 2 — Differential Simulator Verification
A fast local forward simulator (`simulate_turn`) that disagrees with CodinGame's referee by even 1 integer coordinate or collision tie-break will cause MCTS, Beam Search, or RHEA to hallucinate winning lines and blunder live games.
1. **Capture ground-truth transitions:** Run one `cg_cli.py test ... --log-out baseline.log` with temporary `stderr` logging of raw `stdin` lines per turn (remember to disable verbose `stderr` afterward per [Concept 2](02_simulation_speed_and_time_budget.md)).
2. **Assert bit-for-bit parity locally:** Replay `(turn_t_state, my_stdout_t, opp_stdout_t)` through your local `simulate_turn` and assert exact equality against `turn_{t+1}_state` parsed from `stdin` (positions, cooldowns, resources, scores, eliminations).
3. **Inspect opponent next-turn states too:** As Legend post-mortems highlight (e.g., *Agade*'s Code of Kutulu debugging insight in [Post-Mortems & Resources](../post_mortems_and_resources.md)), checking predicted opponent positions against next-turn `stdin` catches subtle movement/spawn order bugs immediately.

### Phase 3 — Local Self-Play, Multi-Case Bench & Statistical Gating
Never spend scarce CodinGame API `test_games` quotas on syntax checks or latency sweeps:
1. **Latency & Crash Gate (Bot Programming):** Extract captured Turn-1 and late-game `stdin` snapshots and run [`local_arena.py bench`](../tools/local_arena.py) (`--first-turn-budget-ms 850 --budget-ms 40`) before touching the API.
2. **Multi-Case Score Gate (Optimization):** Instrument local score output via `emit_local_score(score, enabled=...)` (`opt_template.py`) or `#ifdef LOCAL_BENCH` (`cpp_opt_template.md`) so `CG_LOCAL_BENCH=1` prints `BENCH_SCORE: <val>` to `stderr`, and run [`opt_bench.py`](../tools/opt_bench.py) with `--baseline-json` / `--save-json` across a fixed local suite.
3. **A/B Matchmaking & Stopping Rules (Bot Programming):**
   - For games with an open-source Java/C++ referee (or your verified local `simulate_turn`), run high-volume local matches using `cg-brutaltester`, `new-cg-brutaltester`, or `psyleague` (see [Technique 10](../techniques/10_fast_state_and_autotuning.md)).
   - Feed win/loss/draw counts into [`local_arena.py stats`](../tools/local_arena.py) (Wilson CI) or use **SPRT** so you only `submit` when the improvement clears statistical noise rather than overwriting a working TrueSkill bot on a lucky 3–2 streak.

### Phase 4 — Automated Parameter Tuning in a 3–6 Hour Window
Manual weight tweaking wastes contest hours. Once your simulator and search are stable:
1. **Freeze a diverse local benchmark suite:** Include 10–30 varied seeds/testcases (small maps, dense maps, symmetric/asymmetric spawns, edge sizes) so tuning does not overfit to the 3 IDE sample cases.
2. **Run `spsa_optimize` (or Optuna / CMA-ES):** Use `spsa_optimize` from [`advanced_algorithms.py`](../templates/advanced_algorithms.py) for `5–15` evaluation weights; it estimates a full $d$-dimensional gradient in **2 evaluations per iteration** regardless of $d$ (see [Technique 10](../techniques/10_fast_state_and_autotuning.md)).
3. **Validate out-of-sample:** Re-evaluate the tuned weights on held-out seeds and gate against the un-tuned baseline via `opt_bench.py` or `local_arena.py stats`.

### Phase 5 — Ranked Telemetry & Multi-Page Battle Mining
CodinGame strips all `stderr` from ranked battles, and `cg_cli.py` only prints one page of battles:
1. **Understand the `cg_cli.py battles` limitation:** `python cg_cli.py battles <kind> <id> --submission <id>` calls a single page and does **not** expose `from` or `before` pagination flags.
2. **Automate full battle mining via `CodinGameClient.get_battles`:** In [`cg/client.py`](../../cg/client.py), `CodinGameClient.get_battles(kind, game_id, submission=..., from_id=..., before=...)` supports both cursor parameters:
   - Store battle records locally (e.g., `battles_<submission_id>.jsonl` keyed by `game_id`).
   - Because parallel ranking games finish **out of `game_id` order**, pass `from_id` equal to the **lowest unfinished `game_id`** (`done == False`) from your local log (or highest `game_id` if all stored games are done).
   - Keep `from_id` fixed and paginate backward using `before = resp["next_before"]` until `next_before` is absent.
3. **Extract loss diagnostics & `MESSAGE` tags:** Fetch lost or tied `game_id`s via `CodinGameClient.get_game_log(game_id)` (or `cg_cli.py game <id>`), count `MESSAGE` tags (`fb1` emergency fallbacks, depth drops `d1..d2`, near-timeouts `t4[5-9]`), and immediately debug losses with `cg_cli.py test ... --replay <game_id>` (remembering rate limits in [Concept 4](04_cg_cli_workflow_and_debugging.md)).

---

## Team + AI-Agent Governance Under ODC 2026 Rules

1. **Single Submitter Rule:** In Bot Programming (Qualifiers & Final), every `submit` **unconditionally overwrites** the team's active bot and resets the 100-comparison TrueSkill evaluation. Designate **one** submitter/agent runner and never pass `--overwrite-ide-code` unless the team agrees. *(In Semi-final Optimization, overwrites are score-guarded, but single-branch coordination still prevents stale submissions.)*
2. **CodinGame Single-File Inline-Paste Rule (C++17):** CodinGame compiles a single source file and **cannot** resolve `#include "cpp_advanced_algorithms.hpp"`. Copy-paste only the required `namespace cg` structs/functions inline into your single-file `bot.cpp`.
3. **Avoid `DeadlineGuard` Namespace Collision:** Both `cpp_bot_template.md` and `cpp_opt_template.md` define a global `struct DeadlineGuard`, while [`cpp_advanced_algorithms.hpp`](../templates/cpp_advanced_algorithms.hpp) defines `cg::DeadlineGuard` (with slightly different constructor units: `double budget_s` vs `int64_t budget_ms`). **Never** add `using namespace cg;` at global scope when pasting `namespace cg` snippets; always qualify `cg::DeadlineGuard`, `cg::mcts_uct`, etc., explicitly.

---

## Related Guides
- [Concept 4 — `cg_cli.py` Workflow, Rate Limits & Ranked Telemetry](04_cg_cli_workflow_and_debugging.md)
- [Concept 5 — 6–7h Live Contest Checklist & Top Fatal Pitfalls](05_live_contest_checklist_and_pitfalls.md)
- [Concept 7 — Optimization Challenge Playbook (ODC Semi-Finals)](07_optimization_challenge_playbook.md)
- [Technique 10 — Fast State Representation & Automated Tuning](../techniques/10_fast_state_and_autotuning.md)
- [Post-Mortems & Curated Resources](../post_mortems_and_resources.md)
