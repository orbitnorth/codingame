# Concept 4 — `cg_cli.py` Workflow, Rate Limits & Ranked Telemetry

> *"In a 6–7 hour contest, fast test-log feedback and zero silent `-1` crashes beat blind submissions every time."*

This guide covers the exact operational workflow using `cg_cli.py` and `cg/client.py`, API quota hygiene, ranked vs. test-game telemetry, and the `stdin`/`stdout` failure modes that cause `-1` eliminations.

---

## 1. Auth Bootstrap & Exact `cg_cli.py` Command Loop

### OAuth Token Bootstrap
`cg_cli.py` has **no** `auth` or `login` subcommand; it expects a valid Bearer token at `~/.config/codingame/token` (`DEFAULT_TOKEN_PATH` in `cg/client.py`).

1. Verify your current token before contest start:
   ```sh
   python cg_cli.py me
   ```
2. If `~/.config/codingame/token` is missing, expired, or returns `HTTP 401`, bootstrap it via `CodinGameClient.start_device_flow()` and `poll_device_token()` in `cg/client.py`:
   ```sh
   python -c "from cg.client import CodinGameClient; c = CodinGameClient(); d = c.start_device_flow('ODC Bot CLI'); print(d['verification_uri_complete'], 'code:', d['user_code']); p = c.poll_device_token(d['device_code'], d.get('interval', 5), d.get('expires_in', 900)); print('Saved:', p)"
   ```
   Open the printed `verification_uri_complete` URL in your browser, confirm `user_code`, and click **Accept**. (Alternatively, use the `curl` RFC 8628 device-flow snippet in `.agents/skills/codingame/SKILL.md`.)

### Contest Command Loop (Verified `cg_cli.py` Flags)

1. **Discover & Inspect the Challenge** (note: join squads in the browser UI before start):
   ```sh
   python cg_cli.py browse --challenges
   python cg_cli.py info challenge <public_id>
   python cg_cli.py info challenge <public_id> --stub
   python cg_cli.py info challenge <public_id> --opponents
   python cg_cli.py info challenge <public_id> --limits
   ```
   - Check the `Languages:` line from `info` for exact `--language` IDs (`Python3`, `C++`, etc.). Both `test` and `submit` default `--language` to `Python3`.
   - `--stats` is supported only for `puzzle`, not `challenge`.

2. **Inspect Team Code Saved in the CodinGame IDE:**
   ```sh
   python cg_cli.py code challenge <public_id> --language Python3
   ```
   Useful for syncing with teammates who prototype in the web IDE. Remember that `cg_cli.py` keeps your local files separate from the web IDE unless you explicitly request an overwrite.

3. **Run Local Test Games & Save Full Logs:**
   ```sh
   python cg_cli.py test challenge <public_id> bots/odc_qualifiers/bot.py --language Python3 --opponents boss --log-out test_boss.log
   ```
   - `--opponents` defaults to `["boss"]` and accepts `default`, `boss`, `me`, or one or more numeric `agent_id`s from `info challenge <public_id> --opponents`.
   - `--format` accepts `text` (default) or `json`.
   - **Replay an exact ranked battle or test game** (same map seed, opponents, and seat index):
     ```sh
     python cg_cli.py test challenge <public_id> bots/odc_qualifiers/bot.py --language Python3 --replay <game_id> --log-out replay.log
     ```
   - **IDE Sync Flags (use with caution):** `test` supports `--show-in-ide`, `--overwrite-ide-code`, and `--overwrite-ide-params`. Because `--overwrite-ide-code` **unconditionally replaces** the code currently saved in the challenge IDE without checking for teammates' unsaved edits, never pass it unless your team explicitly agrees to overwrite the IDE editor.

4. **Submit & Track TrueSkill Progress:**
   ```sh
   python cg_cli.py submit challenge <public_id> bots/odc_qualifiers/bot.py --language Python3
   python cg_cli.py submissions challenge <public_id>
   python cg_cli.py progress challenge <public_id>
   python cg_cli.py battles challenge <public_id> --submission <submission_id>
   python cg_cli.py game <game_id> --format text
   python cg_cli.py leaderboard challenge <public_id> --around-me
   ```
   - `submissions challenge <public_id>` lists past submissions (with `[*]` on the active one) and gives the `<submission_id>` needed for `battles --submission <id>` or `submissions challenge <public_id> --submission-id <id>`.
   - Note that `leaderboard` enables `--around-me` by default.
   - Other useful commands in `cg_cli.py`: `register <id> [--form-json ...] [--squad-id ...]`, `squads <id> [--search ...] [--create ...] [--join ...]`, `teams <id> [--company ...] [--school-id ...] [--search-schools ...]`, and `me [--nickname ...] [--quests]`.

---

## 2. Rate Limits & Play-Window Hygiene

Every CodinGame endpoint enforces hard quotas (visible via `info challenge <public_id> --limits` and returned in `limits` on `test`/`submit`/`progress` responses):

| Limit / Error | Typical Window or Code | Correct Operational Response |
|---|---|---|
| **API Requests** | `requests_1m` (120/min authenticated) | `cg/client.py` passes `wait=30` on `test` runs (1 request per 30s). Poll `progress` every **60–90s**, never in a tight `while True` loop. |
| **Test Games** | `test_games_1m` (10), `5m` (20), `1h` (80), `24h` (600) | Do latency/crash benchmarking locally first with `../tools/local_arena.py`; spend API `test` games on actual opponent matchups and `--replay` debugging. |
| **Submissions** | `submits_5m` (5), `30m` (20), `1h` (40), `5h` (100) | Only submit after passing local + `test` gates; see [Concept 3](03_trueskill_and_odc_contest_strategy.md) for TrueSkill pacing. |
| **`409 test-game-running`** | Only 1 test game runs at a time per user | Wait for the active `test_game_id` (`poll_url`) to finish before launching another `cg_cli.py test`. |
| **`409 challenge-paused`** | Outside site `play_windows` | Stop calling `test`/`submit` until `next_play_window` / `Retry-After`; read-only `progress`, `battles`, and `leaderboard` continue working. |
| **`429 rate-limited`** | Quota window exhausted | Respect `Retry-After` / `retry_after_seconds` strictly; retrying early fails again. |

**Local Battle Bookkeeping:** The `battles` endpoint reports `game_id`, `done`, `my_position` (`0` = 1st place), and `ended_at`, but does not include game scores or seeds. Record `submission_id` → commit/version notes locally, and fetch `cg_cli.py game <game_id>` on losses to inspect seeds, scores, and `stdout` telemetry.

---

## 3. Telemetry & Debugging (`stderr` vs `MESSAGE`)

- **Test Games (`cg_cli.py test`):** Your `stderr` output appears frame-by-frame alongside referee messages and every player's `stdout`. Guard debug prints behind a flag (see [bot_template.py](../templates/bot_template.py)) so hot simulation loops stay fast.
- **Ranked Battles (`cg_cli.py game <id>`):** CodinGame **strips all `stderr`** in ranked games; only `stdout` survives in the battle log.
- **Compact `MESSAGE` Telemetry (When Supported):** If the game statement allows a message suffix or `MESSAGE <text>` action, emit a short tag (`<= 20` chars) encoding search depth, turn elapsed ms, and fallback triggers:
  ```python
  # Example tag: d4 (depth 4), t31 (31 ms), fb0 (no emergency fallback)
  tag = f"M:d{depth}|t{elapsed_ms:.0f}|fb{used_fallback}"
  ```
  Grepping battle logs (`cg_cli.py game <id>`) for `fb1` or `t4[5-9]` immediately surfaces near-timeouts across 100 ranked games that would otherwise go unnoticed.
- **Capturing Fixtures for Local Benchmarking:** During a `test` run, temporarily log Turn 1 and any slow/tricky turn's exact `stdin` lines to `stderr` (saving via `--log-out`), extract those lines into a fixture file, and benchmark single-bot turn latency and crash safety locally with [local_arena.py](../tools/local_arena.py) (`bench` mode — a single-bot `stdin`-fixture latency/crash benchmarker, not a 2-bot game referee).

---

## 4. Common `stdin`/`stdout` Fatal Errors (`-1` Score Causes)

A single turn error eliminates your bot with `-1` regardless of prior score (see [Concept 2](02_simulation_speed_and_time_budget.md) for budget tuning):

| Symptom in Log | Root Cause | Fix |
|---|---|---|
| `$0 has not provided N lines in time` (bot appears idle) | Buffered `stdout` not flushed | Always pass `flush=True` in Python `print(..., flush=True)` or call `std::cout.flush()` in C++ every turn. |
| Timeout or `EOFError` / misaligned entity parse on Turn 2 | Early `break` or `continue` skipped remaining `stdin` lines of Turn 1 | **Read the entire turn input before deciding or breaking**; keep `parse_turn()` unconditional. |
| `Invalid action` showing debug text | Printed debug info to `stdout` instead of `stderr` | Route all `dbg(...)` calls strictly to `sys.stderr` / `std::cerr`. |
| Slow I/O or `RecursionError` on `15×15`+ grids | Using `input()` or recursive DFS exceeding Python's `1000`-frame limit | Use `sys.stdin.readline` ([bot_template.py](../templates/bot_template.py)) and iterative BFS/DFS (`collections.deque` / explicit stack). |
| Turn 1 timeout despite `1000 ms` limit | Calling `sys.stdin.readline()` twice for the first line of the turn loop | Pass `first_line` cleanly into `parse_turn()` when checking EOF at the top of `while True:` (shown in [bot_template.py](../templates/bot_template.py)). |

---

## Related Guides
- [Concept 2 — Simulation Speed, `50 ms` Budgets & Time Management](02_simulation_speed_and_time_budget.md)
- [Concept 3 — TrueSkill Ranking & ODC Contest Strategy](03_trueskill_and_odc_contest_strategy.md)
- [Concept 5 — 6–7h Live Contest Checklist & Top Fatal Pitfalls](05_live_contest_checklist_and_pitfalls.md)
- [Starter Bot Template (`templates/bot_template.py`)](../templates/bot_template.py)
- [Local Fixture Benchmarker & Wilson CI Tool (`tools/local_arena.py`)](../tools/local_arena.py)
