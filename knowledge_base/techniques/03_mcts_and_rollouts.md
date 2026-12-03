# Technique 3 — Monte Carlo Tree Search (MCTS) & Rollouts

## 1. Flat Monte Carlo Rollouts
- **What it is:** Generate `K` candidate first moves (or action sequences), simulate each forward to depth `D` (or terminal state) using a fast **heuristic policy** (light playout), and pick the move with highest simulated score.
- **Best For:** Games where a fast forward simulator is easy to write (*Code vs Zombies* reached `100%` / `83,930` pts using greedy-policy rollouts within `55 ms`).

## 2. UCT / MCTS (Asymmetric Tree Search)
- **What it is:** Builds a search tree iteratively using 4 phases:
  1. **Selection:** Walk down the tree picking child maximizing $\text{UCB1} = \bar{X}_i + C \sqrt{\frac{\ln N}{n_i}}$.
  2. **Expansion:** Add an untried child node.
  3. **Simulation (Rollout):** Play out to terminal/depth limit using a fast heuristic policy.
  4. **Backpropagation:** Update visit counts $n_i$ and total reward $Q_i$ back to the root.

## Legend Pro-Tips (from CodinGame Post-Mortems)
1. **Heuristic-Guided Rollouts (Light Playouts):** Pure uniform-random rollouts are too noisy in tactical games; bias rollouts with a cheap domain heuristic (e.g., move toward target / avoid instant death).
2. **Tree Reuse Across Turns:** Save the root node's child subtree matching the played move and re-root at it on the next turn so previous simulations carry over.
3. **Batch Time Checks:** Do **not** call `time.perf_counter()` every single rollout; check every `64` or `128` iterations (`if (iters & 127) == 0:`).
4. **Tuning $C$:** Typical $C \approx \sqrt{2}$ when rewards are normalized to `[0, 1]`; scale $C$ proportionally if rewards are raw scores.
