# AI Agent Solver Guide — ODC Champions 2026 & CodinGame

> **Start here if you are an AI coding agent** joining this workspace (`e:\Univ\codingame`) to solve an ODC Champions 2026 round or any CodinGame Bot Programming / Optimization / Code Golf problem.

---

## 1. Repository Map

| Path | Purpose |
|---|---|
| `cg/client.py`, `cg_cli.py` | Zero-dependency CodinGame REST API v1 client & CLI (uses OAuth token at `~/.config/codingame/token`; **never print the token**) |
| `.agents/skills/codingame/` | Official CodinGame agent skill (`SKILL.md`), full API reference (`references/api.md`), and league rules (`references/leagues.md`) |
| `knowledge_base/README.md` | Master index of all archetypes, algorithms, concepts, templates, tools, and 14 solved reference bots |
| `knowledge_base/archetypes/` | 5 general problem families (`01` Physics, `02` Grid/Graph, `03` Squads/Economy, `04` Fog/FFA, `05` Simultaneous Duels) |
| `knowledge_base/techniques/` | 10 algorithm guides (`01` BFS/Voronoi, `02` Beam/Minimax, `03` MCTS/Rollouts, `04` SA/GA, `05` Hungarian/Dinic, `06` ID/Zobrist/Bitboards, `07` Simultaneous/Opponent Modeling, `08` RHEA/Advanced MCTS, `09` LNS/LAHC/Chokudai, `10` Fast State/SPSA) |
| `knowledge_base/concepts/` | 7 contest & engineering guides (`01` Eval, `02` `50ms` Speed, `03` TrueSkill/ODC Strategy, `04` `cg_cli.py` & Rate Limits, `05` 6–7h Checklist, `06` Agentic Workflow, `07` Optimization Playbook) |
| `knowledge_base/templates/` | Python 3 & C++17 starter bots (`bot_template.py`, `opt_template.py`, `cpp_bot_template.md`, `cpp_opt_template.md`) + algorithm libraries (`algorithms_snippets.py`, `advanced_algorithms.py`, `cpp_advanced_algorithms.hpp`) |
| `knowledge_base/tools/` | Agent solver automation CLI tools (see Section 2) |
| `knowledge_base/01_`–`14_/` | 14 solved & tested CodinGame Bot Programming reference bots (`bot.py` + `NOTES.md`) |
| `knowledge_base/post_mortems_and_resources.md` | Curated CodinGame Legend post-mortems & external references |
| `ODC_CHAMPIONS_2026.md`, `ODC_PLAYBOOK.md` | Official ODC 2026 rules, schedule, overwrite semantics, and contest-day checklist |

---

## 2. Agent Solver Tools (`knowledge_base/tools/`)

Always run Python with `-B` (`python -B ...`) to avoid cluttering the workspace with `__pycache__`.

| Tool | What It Does | Command |
|---|---|---|
| `scaffold.py` | **Phase 0:** Fetches rules, `--stub`, `--limits`, `--opponents` -> creates `bots/<slug>/SPEC.md`, `fixtures/`, `logs/`, `bot.py` (or `bot.cpp`) | `python -B knowledge_base/tools/scaffold.py challenge <id> --lang python` |
| `local_arena.py` | **Local Bench & Stats:** Single-bot `stdin` latency/crash `bench` (`850ms`/`40ms`) + Wilson CI A/B `stats` (`SHIP`/`REJECT`) | `python -B knowledge_base/tools/local_arena.py bench --cmd "python -B bots/<slug>/bot.py" --input <fixture> --mode step ...` |
| `log_extractor.py` | **Fixture Extractor:** Extracts `STDIN:` lines and `seed`/`options` metadata from saved `cg_cli.py test` logs | `python -B knowledge_base/tools/log_extractor.py bots/<slug>/logs/test.log --out-fixture bots/<slug>/fixtures/t1.txt` |
| `self_play.py` | **Local A/B Arena:** Parallel swapped-seat matches against a local referee with SPRT early stopping | `python -B knowledge_base/tools/self_play.py --referee "python -B ref.py" --bot-a ... --bot-b ... --games 40` |
| `opt_bench.py` | **Optimization Bench:** Multi-case `BENCH_SCORE` runner + `--baseline-json` regression diffing | `python -B knowledge_base/tools/opt_bench.py --cmd "python -B bot.py" --cases cases/ --objective maximize` |
| `battle_miner.py` | **Ranked Telemetry:** Paginates `get_battles` into `battles_<sub_id>.jsonl`, downloads lost logs, extracts `seed` & `MESSAGE` tag counts | `python -B knowledge_base/tools/battle_miner.py challenge <id> --max-loss-logs 5` |
| `cpp_bundler.py` | **C++17 Single-File:** Inlines local `#include "..."` headers (e.g. `cpp_advanced_algorithms.hpp`) into one CodinGame-ready `.cpp` | `python -B knowledge_base/tools/cpp_bundler.py bots/<slug>/bot.cpp -o bots/<slug>/submission.cpp` |

---

## 3. Standard Agentic Solving Loop (Phases 0–5)

1. **Phase 0 — Scaffold & Classify (<5 min):**
   - Ask the user for `<public_id>` (from the IDE **Agent** button) after they join their squad in the browser.
   - Run `scaffold.py challenge <public_id> --lang python` (or `cpp`).
   - Read `bots/<slug>/SPEC.md`, classify into `knowledge_base/archetypes/01–05`, and note exact turn limits (`1000ms` T1 / `50–100ms` TN) and action format.
2. **Phase 1 — Crash-Proof Baseline (min 5–30):**
   - Implement exact `--stub` parsing and a safe fallback move first.
   - Smoke-test once: `python -B cg_cli.py test challenge <public_id> bots/<slug>/bot.py --opponents default --log-out bots/<slug>/logs/t0.log`.
   - Submit early (`python -B cg_cli.py submit ...`) to enter the TrueSkill queue.
3. **Phase 2 — Differential Simulator & Local Fixtures:**
   - Capture `STDIN:` lines from a test log via `log_extractor.py`, verify turn latency via `local_arena.py bench`, and validate any local `simulate_turn` against turn-by-turn `stdin` transitions.
4. **Phase 3 — Search Upgrade & Statistical Gating:**
   - Apply the archetype's Level 2–3 algorithm (`templates/algorithms_snippets.py`, `advanced_algorithms.py`, or `cpp_advanced_algorithms.hpp`).
   - Gate changes locally via `self_play.py` (SPRT) or `local_arena.py stats` (Wilson CI), then verify on CodinGame with `cg_cli.py test ... --opponents boss` before submitting.
5. **Phase 4 — Ranked Battle Mining & Replay Debugging:**
   - Run `battle_miner.py` to pull finished battles and lost logs (`loss_<game_id>.log`).
   - Replay lost seeds with `python -B cg_cli.py test challenge <public_id> bots/<slug>/bot.py --replay <game_id>`.
   - Use compact `MESSAGE <tag>` outputs to diagnose ranked-game behavior (since `stderr` is stripped in ranked games).

---

## 4. Non-Negotiable Rules & Pitfalls

- **Never play Arcade games:** Classic puzzles, Clash of Code, and **Coding Escape (ODC Quarter-finals)** are `arcade: true` human-only (`403 arcade-game`). Do not attempt to play or solve them via API.
- **ODC Unconditional Overwrite (Bot Programming):** Every `submit` overwrites the team's active bot and restarts the **100-comparison** TrueSkill evaluation. Never overwrite a stronger bot with an unverified experiment, and freeze risky edits ~30 minutes before round close.
- **Rate Limits:** Respect `submits_5m=5`, `test_games_1m=10`, `requests_1m=120`. Always use `--wait 30` (default in `cg/client.py`) instead of tight polling, and honor `429 Retry-After`.
- **IDE Isolation:** Never pass `--overwrite-ide-code` unless the user explicitly asks.
- **C++17 Single-File Rule:** CodinGame compiles one file only—always bundle via `cpp_bundler.py` and qualify `cg::...` explicitly (do **not** put `using namespace cg;` at global scope to avoid `DeadlineGuard` collisions).
- **Never print the token:** Keep `~/.config/codingame/token` out of stdout, logs, and commits.
