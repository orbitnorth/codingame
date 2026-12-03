# Concept 1 — Evaluation Functions (`eval`) & Domain Heuristics

> *"Search algorithms (Beam, Alpha-Beta, MCTS, SA) are only as smart as the evaluation function at their leaves."*

## 1. Anatomy of a Winning `eval(state)`
A strong evaluation function combines **Material + Production/Tempo + Positioning/Territory + Threat**:
$$\text{eval}(s) = w_1 \cdot \text{ScoreDiff} + w_2 \cdot \text{EconomyRate} + w_3 \cdot \text{TerritoryVoronoi} - w_4 \cdot \text{DangerPenalty}$$

### Deductions from Our 14 Solved Bots
| Heuristic Pattern | Formula / Rule | Proven In |
|---|---|---|
| **Value-per-Effort ROI** | `reward / (cost * (dist + 1))` | *Ghost in the Cell*, *Caribbean*, *Code4Life* |
| **Phase Weighting** | `2.2x` on growth resources early (`turn < 20`), then score | *Ants* (`480` vs `90`) |
| **Defense-Weighted Target** | `dist_to_unit + alpha * dist_to_my_base` | *Fantastic Bits*, *Spider Attack* |
| **Dead-End / Mobility** | `voronoi_cells`, `reachable_area`, `free_neighbors` | *Tron Battle*, *Cellularena*, *Ocean of Code* |
| **Push-Your-Luck Banking** | Force deposit/surface when `pending >= 3` | *Seabed Security* (`72` vs `20`) |
| **Drift Compensation** | `target - k * velocity` | *Mad Pod Racing* (Silver #8) |

## 2. Common Pitfalls & Fixes
1. **Horizon Effect:** Rewarding only immediate points causes bots to ignore multi-turn setups. Add a **potential term** (e.g., distance to next objective, production rate, or Voronoi territory).
2. **Terminal State Scaling:** Always return `±10**9` (plus `-depth` for faster wins / `+depth` for slower losses) on win/loss so the bot never prefers a high-material loss over a low-material win.
3. **Symmetry & Normalization:** Keep `eval(s)` zero-sum (`my_val - opp_val`) in 1v1 games so Alpha-Beta and MCTS behave consistently.
