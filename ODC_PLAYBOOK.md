# ODC Champions 2026 — Contest-Day Quick Playbook

## 1. Before Round Start (08:00 GMT+1)
1. Log into your CodinGame account and **join your team/squad in the browser UI** (squads cannot be joined via API once the contest starts).
2. Open the challenge IDE and click the **Agent** button above the editor to confirm the `public_id` (e.g. `odc-2026-qualifications-...`).

## 2. Pull Rules & I/O Spec Immediately (09:00 GMT+1)
```sh
python cg_cli.py info challenge <public_id>
python cg_cli.py info challenge <public_id> --stub
python cg_cli.py info challenge <public_id> --opponents
python cg_cli.py info challenge <public_id> --limits
```

## 3. Build & Test Locally
1. Copy `bots/template_bot.py` to `bots/odc_qualifiers/bot.py`.
2. Keep a valid fallback move and enforce `deadline` (`40ms` for `50ms` limits) — a single timeout or invalid `stdout` line scores `-1`.
3. Run test games against `boss` / `default` / top opponents:
```sh
python cg_cli.py test challenge <public_id> bots/odc_qualifiers/bot.py --opponents boss
python cg_cli.py test challenge <public_id> bots/odc_qualifiers/bot.py --replay <game_id>
```

## 4. Submit & Monitor (Team Discipline)
- **Bot Programming overwrites unconditionally:** Designate **one** teammate/branch to run `submit` so nobody accidentally overwrites a stronger bot or resets the 100-comparison TrueSkill queue late in the round.
- **Optimization overwrites only on higher score:** Safe to submit verified improvements.
```sh
python cg_cli.py submit challenge <public_id> bots/odc_qualifiers/bot.py
python cg_cli.py progress challenge <public_id>
python cg_cli.py battles challenge <public_id>
python cg_cli.py game <lost_game_id>
python cg_cli.py leaderboard challenge <public_id>
```
