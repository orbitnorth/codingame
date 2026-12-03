# Concept 3 — TrueSkill Ranking & ODC Contest Strategy

## 1. How TrueSkill Works in ODC Bot Programming
- CodinGame ranks bots using **TrueSkill**: each submission has skill $\mu$ and uncertainty $\sigma$, ranked conservatively ($\mu - 3\sigma$).
- New submissions start with high $\sigma$ and play **at least 100 comparisons** against other participants' bots, followed by a **mandatory post-close recalculation** after submission freeze.
- **Static-Bot Variance Insight:** Community post-mortems (*Psyho*, *CodinGame Ranking Rework*) show that recent matches carry higher weight when win-rates converge—meaning early leaderboard ranks (before 100 battles) are noisy. Never panic-overwrite a strong bot over a single unlucky early loss.

## 2. Optimal 6-Hour ODC Qualifier Pacing
| Time Window | Focus | Goal |
|---|---|---|
| **0:00 – 0:20** | Read statement + `--stub`, inspect constraints & turn limits | Identify the **Archetype** & build a crash-proof parser + valid baseline |
| **0:20 – 1:00** | Implement core heuristic + target splitting / fallback | **First clean submission** (beat default/basic bots, verify zero `-1` crashes) |
| **1:00 – 3:00** | Build exact forward simulator + inspect lost battle logs (`cg_cli.py game <id>`) | Upgrade to **BFS / Voronoi / Rollouts / Bayesian tracking** |
| **3:00 – 5:15** | Tune `eval` weights, edge cases, and anytime search within `40 ms` | Test every change via `test-games` winrate before submitting |
| **5:15 – 6:00** | **Stabilization & freeze** (bugfixes only; no untested refactors) | Let final submission complete **100+ comparisons** cleanly before close |

## 3. Team Discipline Rules
- **Single Designated Submitter:** In ODC Bot Programming, any teammate's submit **unconditionally overwrites** the team's active bot (`l'ancien code sera écrasé`). Coordinate in one branch/channel so nobody overwrites a stronger bot or resets the 100-comparison queue late.
- **Use Test Games (`stderr`):** Ranked battle logs strip `stderr`; use `test-games` for `stderr` debugging and `MESSAGE <text>` markers for ranked battle telemetry.
