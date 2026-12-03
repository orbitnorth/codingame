# Technique 7 — Simultaneous Moves, DUCT & Opponent Modeling

Companion to [Archetype 5 — Simultaneous-Turn & Tactical Duels](../archetypes/05_simultaneous_turn_and_tactical_duels.md) for games where both players submit moves blindly on the same turn.

---

## 1. Why Alternating Minimax Fails in Simultaneous Games
- **Pessimistic Minimax (`maximin`):** Assumes the opponent *sees* your exact move before choosing theirs. In simultaneous games this causes overly passive play—your bot dodges every possible attack and refuses profitable 50/50 or bluffing lines.
- **Static-Opponent Assumption:** Assuming the opponent stands still or repeats their previous move gets punished immediately as soon as the opponent adapts or attacks.
- **Right Mental Model:** Each turn is a **simultaneous payoff matrix** $A[i][j]$ over your pruned macro-actions $i \in \{1..M\}$ and opponent macro-actions $j \in \{1..N\}$.

---

## 2. Payoff Matrix, Maximin & Mixed Nash (Small Action Sets)
When you prune each side down to `M, N <= 8` smart macro-actions and evaluate `simulate_turn(state, my_i, opp_j)` for all `M × N` pairs (`<= 64` simulations):

1. **Dominance Pruning:** Drop any row $i$ strictly dominated by another row $i'$ ($\forall j,\; A[i'][j] > A[i][j]$). Repeat for opponent columns.
2. **Pure Dominant / Safe Maximin Baseline:**
   - If a row maximizes `min_j A[i][j]` *and* achieves a clear advantage, play it deterministically (`maximin` guarantees your worst-case floor).
3. **Mixed Nash via Regret Matching (Against Exploitable Predictability):**
   - If the game has rock-paper-scissors or flank-vs-center symmetry (e.g., defending left vs right lane, dodging vs shooting), deterministic play is exploitable.
   - Run **100–200 iterations of Regret Matching** on the `M × N` matrix (`< 0.1 ms`):
     - Maintain cumulative regrets `R_my[i]`, `R_opp[j]` initialized to `0`.
     - At step `t`, pick strategy `p_my[i] ∝ max(0, R_my[i])` (uniform if sum `== 0`), sample/expect against `p_opp`, update `R_my[i] += (A[i] · p_opp) - (p_my · A · p_opp)`.
     - Play from the **time-averaged strategy** `sum_p_my / T` (randomizing with `rng` or picking the mode when one action dominates `> 85%`).

---

## 3. DUCT (Decoupled UCT) & Iterated Best Response (IBR)

### DUCT (Decoupled UCT for Simultaneous MCTS)
Standard [MCTS / UCT](03_mcts_and_rollouts.md) alternates players by depth; in simultaneous games, both players act at **every** node:
- Each node stores independent stats `(W_a, N_a)` for your actions `a` and `(W_b, N_b)` for opponent actions `b`.
- **Selection:** Pick `a* = argmax_a (W_a/N_a + C * sqrt(ln N / N_a))` and independently `b* = argmax_b (W_b/N_b + C * sqrt(ln N / N_b))` (using normalized rewards `r in [0, 1]` for `a` and `1 - r` for `b`).
- **Expansion & Rollout:** Step `simulate_turn(s, a*, b*)`, run a fast heuristic playout to depth `D`, and backpropagate `r` to `a*` and `1 - r` to `b*`.
- **Practical Caveat:** Plain UCB1 can oscillate on coordination/RPS matrices; pair DUCT with **heavy domain pruning** (`<= 6` macro-actions/node) and prefer **Regret Matching** or **Exp3** at the root node if time allows.

### Iterated Best Response (IBR)
Standard technique for continuous physics & multi-turn trajectory games (*Mad Pod Racing*, *Fantastic Bits*, tactical skirmishes):
1. Initialize `opp_seq` for horizon `H = 4..6` turns using a fast greedy opponent heuristic (e.g., chase ball / rush nearest target).
2. Optimize `my_seq` against fixed `opp_seq` using [Beam Search](02_beam_search_and_minimax.md) or [SA / GA](04_simulated_annealing_and_genetic_algos.md).
3. Flip roles: freeze `my_seq` and optimize `opp_seq` against it.
4. Repeat for `2–3` outer iterations inside the `40 ms` budget, then execute `my_seq[0]`.

---

## 4. Lightweight Online Opponent Modeling
Even simple tracking over turns `1..15` shifts winrates dramatically in 100-game TrueSkill pools:

1. **Archetype Classification (Turns `1..15`):**
   - Track opponent aggression (`avg_dist_to_my_base`, early attacks/spells) and economy investment (`spawners_built`, `resource_focus`).
   - Classify online as **Rusher**, **Boom/Greedy**, or **Balanced/Defender**:
     - Against **Rusher**: shift `eval` defensive weights up early and hold cooldowns/interceptors near base.
     - Against **Boom/Greedy**: contest high-value expansion nodes aggressively rather than mirroring passively.
2. **Public Resource & Cooldown Tracking:**
   - Mirror-track opponent cooldowns, bombs/mana, and energy reserves from `stdin` turn observations so your `M × N` payoff matrix never wastes search time assuming the opponent can cast an action currently on cooldown.
3. **Tie-Break & End-Game Awareness:**
   - Track the secondary tie-break score live. When comfortably ahead near turn `max_turns - 10`, bias `eval` toward risk-averse **preserve-lead** lines; when behind, upweight high-variance / aggressive comeback actions.

---

## Related Notes & Techniques
- [Archetype 5 — Simultaneous-Turn & Tactical Duels](../archetypes/05_simultaneous_turn_and_tactical_duels.md)
- [Technique 3 — Monte Carlo Tree Search (MCTS) & Rollouts](03_mcts_and_rollouts.md)
- [Technique 4 — Simulated Annealing (SA) & Genetic Algorithms (GA)](04_simulated_annealing_and_genetic_algos.md)
