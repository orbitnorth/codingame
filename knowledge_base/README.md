# ODC Champions 2026 — Bot Programming & Optimization Knowledge Base

A structured, contest-ready knowledge base combining **general problem archetypes**, **search & optimization techniques**, **engineering, agentic workflows, CLI ops & TrueSkill concepts**, **curated Legend post-mortems**, **14 solved CodinGame Bot Programming reference bots**, and **contest starter templates & local verification tools** for **ODC Qualifiers, Semi-Final Optimization, and Grand Final**.

---

## 1. General Problem Archetypes (`archetypes/`)
- [01 — Continuous Physics & Control](archetypes/01_continuous_physics_control.md) (*Mad Pod Racing*, *Fantastic Bits*, *Mars Lander*, *Code vs Zombies*)
- [02 — Grid & Graph Territory Control](archetypes/02_grid_and_graph_territory.md) (*Tron*, *Cellularena*, *Keep Off The Grass*, *Ghost in the Cell*, *Caribbean*)
- [03 — Multi-Agent Squads & Economy Pipelines](archetypes/03_multi_agent_squads_and_economy.md) (*SnakeByte*, *Spider Attack*, *Ants*, *Code4Life*, *Soak Overflow*)
- [04 — Fog-of-War, Hidden Info & Free-for-All](archetypes/04_fog_of_war_and_ffa.md) (*Ocean of Code*, *Seabed Security*, *Tron Battle*)
- [05 — Simultaneous-Turn & Tactical Duels](archetypes/05_simultaneous_turn_and_tactical_duels.md) (*Legends of Code and Magic*, *Ultimate Tic-Tac-Toe*, *Ataxx*, *Shobu*, *Soak Overflow*)

## 2. Core Algorithms & Search Techniques (`techniques/`)
- [01 — Multi-Source BFS, Flood-Fill & Voronoi Partitioning](techniques/01_bfs_shortest_path_and_voronoi.md)
- [02 — Beam Search & Minimax (Alpha-Beta Pruning)](techniques/02_beam_search_and_minimax.md)
- [03 — Monte Carlo Tree Search (MCTS) & Rollouts](techniques/03_mcts_and_rollouts.md)
- [04 — Simulated Annealing (SA) & Genetic Algorithms (GA)](techniques/04_simulated_annealing_and_genetic_algos.md)
- [05 — Bipartite Assignment (Hungarian) & Max-Flow (Dinic)](techniques/05_assignment_hungarian_and_max_flow.md)
- [06 — Iterative Deepening, Zobrist Hashing & Bitboards](techniques/06_iterative_deepening_zobrist_and_bitboards.md)
- [07 — Simultaneous Moves, DUCT & Opponent Modeling](techniques/07_simultaneous_move_and_opponent_modeling.md)
- [08 — RHEA & Advanced MCTS (Progressive Widening, RAVE/GRAVE, DUCT)](techniques/08_rhea_and_advanced_mcts.md)
- [09 — Metaheuristics: LAHC, Tabu Search, LNS/ALNS & Chokudai Search](techniques/09_metaheuristics_lns_lahc_chokudai.md)
- [10 — Fast State Representation, Bitboards & Automated Tuning (SPSA, CMA-ES, CLOP)](techniques/10_fast_state_and_autotuning.md)

## 3. Heuristics, Engineering & Competition Concepts (`concepts/`)
- [01 — Evaluation Functions (`eval`) & Domain Heuristics](concepts/01_evaluation_functions_and_heuristics.md)
- [02 — Simulation Speed, `50 ms` Budgets & Time Management](concepts/02_simulation_speed_and_time_budget.md)
- [03 — TrueSkill Ranking & ODC Contest Strategy](concepts/03_trueskill_and_odc_contest_strategy.md)
- [04 — `cg_cli.py` Workflow, Rate Limits & Ranked Telemetry](concepts/04_cg_cli_workflow_and_debugging.md)
- [05 — 6–7h Live Contest Checklist & Top Fatal Pitfalls](concepts/05_live_contest_checklist_and_pitfalls.md)
- [06 — Agentic Bot-Solving Workflow & Differential Verification](concepts/06_agentic_bot_solving_workflow.md)
- [07 — Optimization Challenge Playbook (ODC Stage 3 Semi-Final)](concepts/07_optimization_challenge_playbook.md)
- [Curated Legend Post-Mortems, Optimization Write-Ups & Frameworks](post_mortems_and_resources.md)

---

## 4. Solved CodinGame Reference Bots (`01_`–`14_`)

| # | Folder | Game | Archetype | Key Technique | Verified Boss Result |
|---|---|---|---|---|---|
| 01 | [01_mad_pod_racing](01_mad_pod_racing/NOTES.md) | Mad Pod Racing | Physics & Control | Drift compensation (`-3*v`), angle thrust, boost | Silver **#8 / 75,134** (Gold eligible) |
| 02 | [02_coders_of_the_caribbean](02_coders_of_the_caribbean/NOTES.md) | Coders of the Caribbean | Hex-Grid Resource Race | Value/dist scoring + `claimed` target split | **Win** `100` vs `15` |
| 03 | [03_fantastic_bits](03_fantastic_bits/NOTES.md) | Fantastic Bits | 2D Elastic Physics Sports | Defense-weighted assignment + velocity lead | **Win** `4` vs `0` |
| 04 | [04_snakebyte](04_snakebyte/NOTES.md) | SnakeByte (Winter 2026) | Multi-Snake Grid | Per-snake BFS + target & next-cell reservation | **Win** `5` vs `0` |
| 05 | [05_spider_attack](05_spider_attack/NOTES.md) | Spider Attack (Spring 2022) | Multi-Hero Base Defense | Threat-tier sort + mirrored patrols + lead | **Win** `1` vs `0` |
| 06 | [06_ants](06_ants/NOTES.md) | Ants (Spring 2023) | Hex-Graph Economy | Multi-source BFS + egg-first phase weight | **Win** `480` vs `90` |
| 07 | [07_code4life](07_code4life/NOTES.md) | Code4Life | State-Machine Pipeline | Priority FSM + `health/cost` efficiency | **Win** `77` vs `21` |
| 08 | [08_soak_overflow](08_soak_overflow/NOTES.md) | Soak Overflow (Summer 2025) | Tactical Grid Combat | Optimal-range step + bomb/shoot/hunker | **Win** `0` vs `-1` |
| 09 | [09_cellularena](09_cellularena/NOTES.md) | Cellularena (Winter 2024) | Grid Organism Growth | Protein-first + open-degree heuristic | **Win** `15` vs `14` |
| 10 | [10_keep_off_the_grass](10_keep_off_the_grass/NOTES.md) | Keep Off The Grass (Fall 2022) | Territory & Recyclers | Frontier spawning + 1-per-direction split | **Win** `50` vs `1` |
| 11 | [11_ghost_in_the_cell](11_ghost_in_the_cell/NOTES.md) | Ghost in the Cell | Weighted Graph Capture | `prod / (cost * dist)` ROI + garrison | **Win** `1517` vs `97` |
| 12 | [12_seabed_security](12_seabed_security/NOTES.md) | Seabed Security (Fall 2023) | Fog-of-War Scanning | Batch-surface threshold + radar + repulsion | **Win** `72` vs `20` |
| 13 | [13_ocean_of_code](13_ocean_of_code/NOTES.md) | Ocean of Code | Hidden-Location Duel | Exact Bayesian belief set + flood-fill | Clean 207-frame run |
| 14 | [14_tron_battle](14_tron_battle/NOTES.md) | Tron Battle | 2–4 Player Survival | Voronoi territory + flood-fill + degree | **Win** `100` vs `90` |

---

## 5. Contest Templates & Local Testing Tools (`templates/`, `tools/`)
- [Templates Guide — Python 3 vs. C++17 & Contest-Day Usage](templates/README.md)
- [Python 3 Starter Bot Template](templates/bot_template.py) (`sys.stdin.readline`, `DeadlineGuard`, `DEBUG` logger, `MESSAGE` formatter, fallback-first `main()`)
- [Python 3 Optimization Challenge Template](templates/opt_template.py) (`one_shot` & `multi_turn` modes, `parse_turn`, `DeadlineGuard`, `emit_local_score` / `BENCH_SCORE`)
- [C++17 Single-File Bot Template](templates/cpp_bot_template.md) (`std::chrono` `DeadlineGuard`, `DBG(...)` macro, fast I/O, compile flags)
- [C++17 Single-File Optimization Template](templates/cpp_opt_template.md) (`one_shot` & `multi_turn` modes, `LOCAL_BENCH`, MSVC `/W4` & GCC flags)
- [Copy-Paste Algorithm Snippets (Python 3)](templates/algorithms_snippets.py) (`multi_source_bfs`, `voronoi_partition`, `hungarian_min_cost`, iterative `Dinic`, `ZobristTable`, `beam_search`, `simulated_annealing`)
- [Advanced Search & Optimization Snippets (Python 3)](templates/advanced_algorithms.py) (`rhea_search`, `mcts_uct`, `regret_matching`, `duct_search`, `late_acceptance_hill_climbing`, `tabu_search`, `large_neighborhood_search`, `chokudai_search`, `spsa_optimize`)
- [Portable C++17 Advanced Algorithms Header](templates/cpp_advanced_algorithms.hpp) (`namespace cg`: `XorShift64`, bitboards, `cg::DeadlineGuard`, `Zobrist64`, `TranspositionTable`, `alpha_beta_id`, `rhea_search`, `mcts_uct`, `duct_search`, `regret_matching`, LAHC, Tabu, LNS, Chokudai — paste needed blocks inline)
- [Local Verification & Statistical Gating Guide](tools/README.md) (`bench` fixture gating, `stats` Wilson CI, & `opt_bench.py` multi-case evaluator)
- [Local Arena CLI (`local_arena.py`)](tools/local_arena.py) (Windows-safe single-bot `stdin` latency/crash `bench` + A/B Wilson score `stats`)
- [Optimization Multi-Case Benchmarker (`opt_bench.py`)](tools/opt_bench.py) (strict `BENCH_SCORE`/`SCORE:` parsing, Tier-1 completion rate, `--baseline-json` diffing)
- [Phase-0 Contest Bootstrapper (`scaffold.py`)](tools/scaffold.py) (pulls rules, `--stub`, `--limits`, `--opponents` and scaffolds `bots/<slug>/`)
- [Incremental Battle Miner (`battle_miner.py`)](tools/battle_miner.py) (paginates `get_battles` to JSONL, fetches lost logs, summarizes `MESSAGE` tags & seeds)
- [Log & Fixture Extractor (`log_extractor.py`)](tools/log_extractor.py) (extracts `STDIN:` fixtures and `seed`/`options` metadata from CodinGame logs)
- [Parallel A/B Self-Play Runner (`self_play.py`)](tools/self_play.py) (swapped-seat concurrent matches with SPRT `SHIP`/`REJECT` gating)
- [Single-File C++17 Bundler (`cpp_bundler.py`)](tools/cpp_bundler.py) (inlines local `#include "..."` headers into one CodinGame-ready `.cpp` file)
