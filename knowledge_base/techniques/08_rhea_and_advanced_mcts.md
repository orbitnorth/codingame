# Technique 8 — RHEA & Advanced MCTS (Progressive Widening, RAVE, DUCT)

> *"When branching factor explodes or turns are simultaneous, vanilla UCT wastes all its budget expanding unpromising root children. Bias expansion, reuse trees, or switch to Rolling Horizon Evolution."*

This guide upgrades the conceptual introduction in [Technique 3 — MCTS & Rollouts](03_mcts_and_rollouts.md) and [Technique 7 — Simultaneous Moves & DUCT](07_simultaneous_move_and_opponent_modeling.md) into contest-ready algorithms with matching implementations in [`advanced_algorithms.py`](../templates/advanced_algorithms.py) and [`cpp_advanced_algorithms.hpp`](../templates/cpp_advanced_algorithms.hpp).

---

## 1. Rolling Horizon Evolutionary Algorithm (RHEA)

**Best for:** Continuous physics (*Mad Pod Racing*, *Fantastic Bits*, *Mars Lander*), multi-unit macro-action sequences, and optimization games (*Code vs Zombies*) where an `H`-turn action plan is easy to simulate forward (`simulate_turn`) and score at the end of the horizon.

### Core Mechanics
- **Genome Representation:** An action sequence `seq = [a_0, a_1, ..., a_{H-1}]` of horizon length `H` (typically `H = 5..12` in `40 ms` turns).
- **Shift-Buffer Warm Start (`shift_prev`):** At turn `t + 1`, take the best sequence from turn `t`, drop the played head `seq[0]`, shift left (`shift_prev[1:]`), and append a heuristic/random tail gene `tail_action`. This preserves 80–90% of the previous turn's optimization for free!
- **`(1+1) EA` vs. Small-Population GA:**
  - Research by Gaina et al. ([arXiv:2003.12331](https://arxiv.org/abs/2003.12331)) and CodinGame physics winners shows that under tight `40 ms` budgets, **`pop_size = 1` (`1+1 EA` / hill-climbing on the shifted horizon)** often outperforms large populations (`pop_size = 20+`) because every extra evaluation goes directly into deepening the best trajectory rather than maintaining weak chromosomes.
  - Use `pop_size > 1` (`4..12`) when the fitness landscape is strongly multi-modal (e.g., choosing left vs. right obstacle bypass).
- **Heuristic-Biased Mutation:** Mutate 1–2 genes per step, biasing the tail or early critical genes toward domain-sensible moves (e.g., steer toward target ± noise rather than uniform `[-18, +18]` + random thrust).
- **Opponent Action Modeling:** Simulate the opponent with either (a) a fast greedy policy (`chase_ball`), (b) your previous turn's predicted opponent horizon, or (c) 1–2 rounds of Iterated Best Response (IBR, see [Technique 7](07_simultaneous_move_and_opponent_modeling.md)).

### Ready-to-Use Symbols
- **Python 3:** `rhea_search(init_horizon, eval_seq_fn, mutate_fn, deadline, pop_size=1, shift_prev=None, seed=None, rng=None)` in [`advanced_algorithms.py`](../templates/advanced_algorithms.py).
- **C++17:** `cg::rhea_search(init_horizon, eval_seq, mutate, guard, pop_size = 1, seed = 42)` returning `cg::RheaResult<Action>` in [`cpp_advanced_algorithms.hpp`](../templates/cpp_advanced_algorithms.hpp).

```python
# Pattern: Rolling-horizon turn loop using rhea_search
best_seq, best_val = rhea_search(
    init_horizon=greedy_horizon(state, H=8),
    eval_seq_fn=lambda seq: simulate_horizon_score(state, seq),
    mutate_fn=mutate_horizon_gene,
    deadline=guard,
    pop_size=1,
    shift_prev=prev_best_seq,
)
prev_best_seq = best_seq
action_to_play = best_seq[0]
```

---

## 2. Advanced MCTS Upgrades

### 2.1 Light Playout Modules & Early Cutoff (Depth-Limited MCTS)
Pure uniform-random rollouts fail in tactical CodinGame contests (noted explicitly in *The Accountant* and *Tororo* post-mortems in [`post_mortems_and_resources.md`](../post_mortems_and_resources.md)):
1. **$\varepsilon$-greedy / Softmax Playouts:** With probability `1 - eps` (e.g., `0.85`), sample from top-2 heuristic actions (attack lethal, move toward objective, avoid hazard); with probability `eps`, pick uniformly so traps are still explored.
2. **Early Depth Cutoff + Heuristic `eval(s_D)`:** Instead of rolling out 100+ turns to game over, roll out `D = 6..15` turns and return a normalized `eval(s_D) in [0, 1]` (e.g., via `0.5 + 0.5 * tanh(raw_score / scale)`). Shorter rollouts yield **5–10x more tree iterations** inside `40 ms` and dramatically lower variance.

### 2.2 Tree Reuse Across Turns
In alternating or deterministic single-player games, keep a reference to the root node across turns:
- After playing `my_act` (and observing `opp_act` on the next turn's `stdin`), locate the matching grandchild node in your tree and re-root there—discarding sibling branches to free memory.
- **Safety Check:** Verify `re_rooted_state == parsed_stdin_state` before reusing! If any discrepancy (fog-of-war reveal or stochastic spawn) occurred, discard the tree and start fresh from the observed state.

### 2.3 Progressive Widening (PW) for Large or Continuous Action Spaces
When a node has `B = 30..500` legal actions (multi-unit joint moves, discretized angles/positions), standard UCT spends `B` visits just expanding every root child once—leaving zero budget for depth `>= 2`.

**Progressive Widening rule:** Cap the number of expanded children at node $u$ with visit count $N(u)$ to:
$$k(N) = \max\left(1, \left\lfloor C_{\text{pw}} \cdot N(u)^{\alpha_{\text{pw}}} \right\rfloor\right), \quad \alpha_{\text{pw}} \in [0.25, 0.5]$$
- Sort candidate actions **once** at node creation by a fast heuristic `prior_fn(state, action)` (descending).
- Only allow UCB1 selection/expansion among the top $k(N)$ actions until $N(u)$ grows large enough to unlock the next candidate.
- **Ready-to-Use Symbols:** Both `mcts_uct(..., pw_c=1.5, pw_alpha=0.5, prior_fn=...)` in [`advanced_algorithms.py`](../templates/advanced_algorithms.py) and `cg::mcts_uct(..., pw_c, pw_alpha, prior_fn)` in [`cpp_advanced_algorithms.hpp`](../templates/cpp_advanced_algorithms.hpp) implement Progressive Widening natively (disabled when `pw_c <= 0`).

### 2.4 RAVE / GRAVE (Rapid Action Value Estimation)
For games where move order is mostly commutative (territory placement like *Cellularena*, *Go/Hex*, card playing, or resource allocation), **AMAF** (All-Moves-As-First) shares rollout statistics across all nodes where action $a$ appeared later in the playout:
$$\text{score}_{\text{RAVE}}(c) = (1 - \beta)\,\bar{X}_c + \beta\,\bar{X}_{\text{AMAF}}(c) + C \sqrt{\frac{\ln N}{n_c}}$$
$$\beta = \frac{n_{\text{amaf}}}{n_c + n_{\text{amaf}} + 4 b^2\, n_c\, n_{\text{amaf}}}, \quad b \approx 0.02\text{–}0.05$$
- When $n_c$ is tiny, $\beta \approx 1$ so the tree trusts AMAF immediately; as $n_c$ grows, $\beta \to 0$ and standard UCT dominates without bias.
- **GRAVE (Generalized RAVE):** When $n_c$ is very small, pull AMAF statistics from the nearest ancestor whose visit count exceeds a threshold `ref_threshold` (e.g., `50`) to eliminate noisy per-leaf AMAF counts.
- **Warning:** Do **not** use RAVE on trajectory/physics games (*Mad Pod Racing*, *SnakeByte*) where taking move `UP` at turn 1 has a completely different meaning from taking `UP` at turn 5; there, action identity should include `(turn_bucket, action)` or RAVE should be skipped in favor of Progressive Widening + Light Playouts.

---

## 3. Actionable DUCT & Regret Matching (Simultaneous Games)

[Technique 7](07_simultaneous_move_and_opponent_modeling.md) explains *why* alternating Minimax fails in simultaneous-turn games. Here is how to wire the runnable building blocks directly:

1. **Multi-Turn Simultaneous Tree (`duct_search` / `cg::duct_search`):**
   - Each node independently selects `my_act` via UCB1 (`reward_01`) and `opp_act` via UCB1 (`1.0 - reward_01`), steps `step_fn(state, my_act, opp_act) -> (next_state, reward_01, done)`, and runs `rollout_fn(state)` returning a score in `[0.0, 1.0]`.
   - Keep `my_actions_fn(s)` and `opp_actions_fn(s)` pruned to the top `4–8` tactical macro-actions per side so the joint matrix `M × N` stays tractable in `40 ms` (just as *pb4* did in *Fall Challenge 2020* for `+60 ELO` in early-game draft and `+25 ELO` in end-game!).
2. **Zero-Sum Matrix Equilibrium (`regret_matching` / `cg::regret_matching`):**
   - When you only need a 1-turn simultaneous mixed strategy over `M × N` macro-actions (e.g., bluffing left vs. right, shield vs. boost, bomb vs. dodge), build the `M × N` payoff matrix by simulating each pair once (`<= 64` sims) and run `regret_matching(payoff_matrix, iterations=200)`.
   - Sample from `row_strategy` (or play `argmax` if one action exceeds `0.85` probability).

---

## 4. C++17 Single-File Pasting & Namespace Warning

> **CRITICAL CODINGAME SUBMISSION RULE:** CodinGame compiles a single source file (`bot.cpp` / `solver.cpp`) and cannot `#include "cpp_advanced_algorithms.hpp"`. Copy-paste only the needed structs/functions from `namespace cg` directly into your submission file.
>
> **DO NOT** write `using namespace cg;` at global scope if you started from `cpp_bot_template.md` or `cpp_opt_template.md`—both templates already define a global `DeadlineGuard` taking `double budget_s`, whereas `cg::DeadlineGuard` takes `int64_t budget_ms`. Always qualify `cg::DeadlineGuard`, `cg::rhea_search`, `cg::mcts_uct`, `cg::duct_search`, and `cg::regret_matching` explicitly.

---

## Related Guides & Templates
- [Technique 3 — MCTS & Rollouts](03_mcts_and_rollouts.md)
- [Technique 7 — Simultaneous Moves, DUCT & Opponent Modeling](07_simultaneous_move_and_opponent_modeling.md)
- [Python Implementations (`advanced_algorithms.py`)](../templates/advanced_algorithms.py)
- [C++17 Implementations (`cpp_advanced_algorithms.hpp`)](../templates/cpp_advanced_algorithms.hpp)
