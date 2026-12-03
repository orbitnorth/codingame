# Local Verification & Statistical Gating Tools

Lightweight CLI utilities in [`local_arena.py`](local_arena.py) for validating single-bot `stdin`/`stdout` performance before spending CodinGame test games or resetting your TrueSkill queue.

> **Important Scope Note:** [`local_arena.py`](local_arena.py) is a **single-bot `stdin`-fixture latency/crash benchmarker (`bench`)** and an **A/B Wilson score confidence-interval calculator (`stats`)**. It is **not** a 2-bot game referee—actual multi-bot matches run on CodinGame via `cg_cli.py test` or a game-specific local simulator.

---

## Mode 1 — `bench`: Single-Bot `stdin` Fixture Benchmark & Latency Gate

Feeds a captured `stdin` fixture (from a `cg_cli.py test` `stderr` dump or hand-crafted test case) into a single bot process and verifies:
- Exit code is `0` (no `ValueError`, `ZeroDivisionError`, `IndexError`, or segfault).
- Output is non-empty and matches `--expected-lines` per turn.
- Every turn finishes within `--first-turn-budget-ms` (Turn 1, default `1000 ms`) and `--budget-ms` (subsequent turns, default `50 ms`).
- Captures `stderr` without hanging on Windows pipes (uses threaded `queue.Queue` readers and guaranteed `proc.kill()` + `proc.wait()` cleanup).

### Examples

**Stream mode** (pipes the entire fixture at once and validates exit code, output line count, and total wall-clock time):
```bash
python -B knowledge_base/tools/local_arena.py bench \
  --cmd "python -B knowledge_base/templates/bot_template.py" \
  --input path/to/turn_fixture.txt \
  --mode stream \
  --turns 5 \
  --expected-lines 1
```

**Interactive step mode** (feeds `--init-lines` first, then sends `--lines-per-turn` lines one turn at a time and measures `turn_1_ms` plus `min / p50 / p95 / max ms` for subsequent turns):
```bash
python -B knowledge_base/tools/local_arena.py bench \
  --cmd "python -B my_bot.py" \
  --input path/to/replay_stdin.txt \
  --mode step \
  --init-lines 2 \
  --lines-per-turn 4 \
  --expected-lines 1 \
  --first-turn-budget-ms 850 \
  --budget-ms 40 \
  --verbose
```

---

## Mode 2 — `stats`: A/B Winrate & Wilson Score Confidence Interval

Prevents premature submissions based on noisy 5-game test runs. Given wins (`W`), losses (`L`), and optional draws (`D`), computes:
- Raw winrate (`W / N`) and effective score rate (`(W + 0.5 * D) / N`)
- 95% Wilson score confidence interval `[lo, hi]` (configurable `--z`, default `1.96`)
- Clear gate verdict against `--baseline` (default `0.50`):
  - `SHIP`: `lo > baseline` (statistically significant improvement)
  - `REJECT`: `hi < baseline` (statistically worse than baseline)
  - `NEED_MORE_GAMES`: confidence interval still spans `baseline`

### Example
```bash
python -B knowledge_base/tools/local_arena.py stats --wins 18 --losses 7 --draws 2
```

For contest TrueSkill queue discipline and when to submit vs wait, see [`../concepts/03_trueskill_and_odc_contest_strategy.md`](../concepts/03_trueskill_and_odc_contest_strategy.md).

---

## Mode 3 — `opt_bench.py`: Optimization Challenge Multi-Case Benchmarker & Regression Gate

Evaluates a one-shot or multi-turn Optimization Challenge solver across a directory, glob, or explicit list of test-case `stdin` files using [`opt_bench.py`](opt_bench.py):
- Enforces `--timeout-ms` per case, `returncode == 0`, and non-empty `stdout`.
- Computes **Tier-1 Completion Rate** (`passed / total`), total & mean score, best/worst case, and wall-clock timing.
- **Strict Score Parsing (`BENCH_SCORE`):** Searches `--score-source` (default `stderr`) for `^(?:BENCH_SCORE|LOCAL_SCORE|SCORE):\s*([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)$` (or custom `--score-regex`). Never silently guesses coordinate numbers from `stdout`; missing scores fail as `MISSING_SCORE` (`exit 1`) unless `--fallback-last-number` is explicitly passed. Empty `--cases` exits `2`.
- Python solvers using [`../templates/opt_template.py`](../templates/opt_template.py) emit `BENCH_SCORE: <score>` when `CG_LOCAL_BENCH=1` is set; C++17 solvers using [`../templates/cpp_opt_template.md`](../templates/cpp_opt_template.md) emit it when compiled with `-DLOCAL_BENCH`.
- **Regression Gate (`--save-json` / `--baseline-json`):** Saves `objective` (`maximize` or `minimize`) and per-case results to JSON, rejects mismatched `--objective` against baseline (`exit 2`), and labels each case `IMPROVED`, `REGRESSED`, `TIE`, or `BROKEN`.

### Examples
```bash
# Run solver with CG_LOCAL_BENCH=1 (or C++ -DLOCAL_BENCH) and save baseline JSON
python -B knowledge_base/tools/opt_bench.py \
  --cmd python -B knowledge_base/templates/opt_template.py \
  --cases path/to/cases/ \
  --objective maximize \
  --save-json baseline.json \
  --verbose

# Compare a new solver revision against baseline.json
python -B knowledge_base/tools/opt_bench.py \
  --cmd ./opt_solver \
  --cases path/to/cases/*.txt \
  --objective maximize \
  --baseline-json baseline.json
```

---

## Mode 4 — `scaffold.py`: Phase-0 Contest Bootstrapper

Pulls rules, `--stub`, `--limits`, and `--opponents` in one call and scaffolds `bots/<slug>/` (`SPEC.md`, `fixtures/`, `logs/`, and `bot.py` or `bot.cpp`):
```bash
python -B knowledge_base/tools/scaffold.py challenge <public_id> --lang python
```

## Mode 5 — `battle_miner.py`: Incremental Battle Sync & Loss Analyzer

Paginates `get_battles` into `battles_<sub_id>.jsonl`, fetches lost battle logs, extracts `seed`, and summarizes `MESSAGE` telemetry tags:
```bash
python -B knowledge_base/tools/battle_miner.py puzzle mad-pod-racing --max-loss-logs 5
```

## Mode 6 — `log_extractor.py`: Fixture & Seed Extractor

Extracts `STDIN:` lines and `seed` / `options` metadata from saved `cg_cli.py test` logs for `local_arena.py bench`:
```bash
python -B knowledge_base/tools/log_extractor.py bots/my_game/logs/test.log \
  --out-fixture bots/my_game/fixtures/turn_dump.txt
```

## Mode 7 — `self_play.py`: Parallel Local A/B Match Runner & SPRT Gate

Runs swapped-seat parallel matches against a local referee (`<referee> <bot0> <bot1> <seed>`) with SPRT early stopping (`SHIP` / `REJECT` / `NEED_MORE_GAMES`):
```bash
python -B knowledge_base/tools/self_play.py \
  --referee "python -B local_ref.py" \
  --bot-a "python -B bots/my_game/bot.py" \
  --bot-b "python -B bots/my_game/bot_prev.py" \
  --games 40 --workers 4
```

## Mode 8 — `cpp_bundler.py`: Single-File C++17 Bundler

Inlines local `#include "..."` headers (such as `cpp_advanced_algorithms.hpp`) and deduplicates `<...>` includes into one CodinGame-ready `.cpp` file:
```bash
python -B knowledge_base/tools/cpp_bundler.py bots/my_game/bot.cpp -o bots/my_game/submission.cpp
```
