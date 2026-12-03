# Concept 5 — 6–7h Live Contest Checklist & Top Fatal Pitfalls

> *"Qualifiers are won as much by discipline—zero `-1` crashes, statistical gating before submits, and protecting the final TrueSkill queue—as by search depth."*

Grounded in the ODC Champions 2026 rules (`09:00–16:00 GMT+1`, 3–4 member teams, unconditional Bot Programming overwrite, minimum 100 TrueSkill comparisons + mandatory post-close recalculation).

---

## 1. Pre-Contest Checklist (J-1 & 08:00–09:00 GMT+1)

1. **Browser Team / Squad Setup (Before Start):**
   - Ensure every 3–4 person team member is registered and **joined the squad in the CodinGame browser UI** before the round opens (`squads` cannot be joined through the API once started).
   - Open the challenge IDE and click the **Agent** button above the editor to confirm the exact `public_id` (e.g. `odc-2026-qualifications-...`).
   - Remember scope boundaries: Bot Programming (Qualifiers & Grand Final) and Optimization (Semi-finals) allow API/`cg_cli.py` and LLM workflows per ODC 2026 Rulebook Section 5; **Coding Escape** (Quarter-finals) is human-only (`arcade: true`) and cannot use the API.
2. **CLI & Local Environment Check:**
   - Verify token validity:
     ```sh
     python cg_cli.py me
     ```
     If missing or expired (`401`), bootstrap `~/.config/codingame/token` via `CodinGameClient.start_device_flow()` and `poll_device_token()` in `cg/client.py` (see [Concept 4](04_cg_cli_workflow_and_debugging.md)).
   - Confirm Python 3 (`python -B`) and/or `g++ -std=c++17 -O2` work locally, and review [Templates Guide](../templates/README.md) (`bot_template.py` / `cpp_bot_template.md`) so Turn-0 setup takes under 2 minutes.
3. **Team Submission Governance:**
   - Designate **one submitter** and one canonical git branch/version log (`submissions.md` or tags, cross-checked with `python cg_cli.py submissions challenge <public_id>`).
   - **Critical Rule:** In Bot Programming, every `submit` **unconditionally overwrites** the team's active arena code (`l'ancien code sera écrasé`) and restarts the 100-game TrueSkill evaluation. *(In Semi-final Optimization, overwrite happens only on a strictly better validator score, though single-submitter discipline still prevents confusion.)*

---

## 2. 6–7 Hour Timeline Execution Checklist (`09:00–16:00 GMT+1`)

| Window | Phase | Concrete Actions & Exit Gate |
|---|---|---|
| **0:00 – 0:20** | **Spec & Safe Baseline** | Run `info challenge <id>` (`--stub`, `--opponents`, `--limits`). Classify problem into [Archetypes 01–05](../archetypes/05_simultaneous_turn_and_tactical_duels.md). Build crash-proof I/O parser + valid fallback action. Pass 1 `cg_cli.py test` vs `default`/`boss` with zero `-1`. |
| **0:20 – 1:00** | **Submission #1** | Add core domain heuristic + target splitting (so multiple units do not dogpile one target). Verify zero `-1` crashes and beat `default`/`boss` → push **Submission #1** to start TrueSkill calibration early. |
| **1:00 – 3:30** | **Simulator & Search Upgrade** | Write exact forward simulator matching game rounding/resolution order. Inspect losses (`submissions` → `battles` → `game <id>` → `test --replay <id>`). Upgrade to Level 2/3 (BFS/Voronoi, Hungarian/Min-Cost, Beam, ID-Alpha-Beta, MCTS, or SA). Gate changes with `local_arena.py bench` (latency/crash on captured `stdin` fixtures) and `local_arena.py stats` (Wilson CI winrate). |
| **3:30 – 5:15** | **Tuning & Edge Cases** | Tune `eval` weights, fix corner/symmetry and tie-break bugs, enforce `35–40 ms` deadline for `50 ms` turns, and verify `MESSAGE` telemetry shows `fb0` across ranked logs. |
| **5:15 – Close** | **Submission Freeze** | **Freeze feature work 45–60 min before close** (`15:00`–`16:00 GMT+1` for 7h window). Only push a hotfix/revert for confirmed `-1` crashes; never reset the 100-comparison queue + post-close recalculation with an untested refactor. |

### Gating Every Candidate Before `submit`
1. **Single-Bot Latency & Crash Gate:** Capture Turn-1 + late-game `stdin` fixtures from a `test` log and run `python -B knowledge_base/tools/local_arena.py bench ...` (`../tools/local_arena.py`) to confirm exit code `0`, exact line counts, and `max_ms < 40 ms`.
2. **Matchup & Statistical Confidence Gate:** Run `cg_cli.py test` against `boss` and top `opponents` IDs, then feed wins/losses/draws into `local_arena.py stats --wins W --losses L --draws D`. Do **not** overwrite a solid ranked submission on a noisy `3–2` sample (`NEED_MORE_GAMES`); wait until the Wilson score lower bound supports `SHIP` (see [Concept 3](03_trueskill_and_odc_contest_strategy.md)).

---

## 3. Top 15 Contest-Ending Pitfalls & Fast Fixes

| # | Pitfall | Symptom | Fast Fix |
|---|---|---|---|
| 1 | **Turn-1 vs Turn-N budget confusion** | Timeout on Turn 2 after using `850 ms` budget | Check `turn_idx == 0` for `FIRST_TURN_BUDGET_S = 0.85`, else `TURN_BUDGET_S = 0.040`. |
| 2 | **Hardcoded `(0, 0)` spawn / corner** | Wins as Player 0, loses or suicides as Player 1 | Derive `my_base` / `opp_base` dynamically from Turn-1 `stdin` or unit positions. |
| 3 | **Stale dead units or old trails** | Bot targets dead entities or avoids cleared cells | Rebuild per-turn entity dicts/sets fresh from `stdin`; expire timed obstacles. |
| 4 | **Division by zero (`dist == 0`)** | `ZeroDivisionError` when standing on target | Always guard denominators with `max(dist, 1)` or `dist + 1`. |
| 5 | **Empty candidate / BFS set** | `ValueError: max() arg is an empty sequence` | Pre-seed `best_action = fallback` before filtering candidates or running search. |
| 6 | **`stderr` inside rollout loops** | Sudden `50 ms` TLE only on complex turns | Disable `dbg()` in rollouts (`ENABLE_DBG = False`); log one summary line per turn. |
| 7 | **Float vs integer rounding mismatch** | Local simulator drifts from CodinGame referee | Match statement truncation/rounding (`int(x)` vs `round()` vs `math.floor`) exactly. |
| 8 | **Post-promotion rule change ignored** | Bot crashes or ignores new mechanic in Bronze/Silver | Re-run `cg_cli.py info challenge <id>` and `--stub` after every league promotion. |
| 9 | **Early-rank panic overwriting** | Dropping rank after overwriting a strong bot at 30% progress | Wait for `100+` comparisons (`progress` near `100%`) before judging TrueSkill rank. |
| 10 | **Missing `flush` or early `break` in parse** | Turn-2 EOF or `$0 has not provided N lines in time` | Parse every turn line unconditionally and always `print(..., flush=True)`. |
| 11 | **Debug print sent to `stdout`** | `Invalid action` `-1` on Turn 1 | Send all logs strictly to `sys.stderr` / `std::cerr`. |
| 12 | **Python `RecursionError` (`1000` frames)** | Crash on large-grid flood-fill / DFS | Use iterative `collections.deque` BFS or an explicit Python list stack. |
| 13 | **Aliased state mutation in search** | Rollout corrupts root game state | Copy only flat arrays/tuples or apply explicit undo steps; never share mutable nested lists. |
| 14 | **Accidental `--overwrite-ide-code` or teammate submit** | Teammate's working bot wiped out mid-contest | Keep `overwrite_ide_code` off; enforce single-submitter rule + git log. |
| 15 | **Hitting `submits_5m` / `test_games_1m` limit** | `429 rate-limited` blocks emergency fix near freeze | Monitor `limits` via `info --limits`; keep a buffer of `>= 2` submits for the final hour. |

---

## Related Guides
- [Concept 3 — TrueSkill Ranking & ODC Contest Strategy](03_trueskill_and_odc_contest_strategy.md)
- [Concept 4 — `cg_cli.py` Workflow, Rate Limits & Ranked Telemetry](04_cg_cli_workflow_and_debugging.md)
- [Archetype 5 — Simultaneous-Turn & Tactical Duels](../archetypes/05_simultaneous_turn_and_tactical_duels.md)
- [Templates Guide (`templates/README.md`)](../templates/README.md)
- [Local Arena Tool (`tools/local_arena.py`)](../tools/local_arena.py)
