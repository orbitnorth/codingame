# Technique 2 — Beam Search & Minimax (Alpha-Beta Pruning)

## 1. Beam Search (Deterministic Multi-Step Planning)
- **What it is:** Breadth-first search that keeps only the top `W` (beam width) states at each depth `d` according to `eval(state)`, pruning the rest.
- **Best For:** Single-player optimization, combo-heavy puzzles, or deterministic tactical planning with medium-to-high branching factor where exhaustive $B^D$ search exceeds `50 ms`.
- **Pro-Tips (from Legend Post-Mortems):**
  - **Eval must reward potential, not just immediate score:** Otherwise the beam prunes states setting up a multi-turn combo.
  - **Dynamic Beam Width:** Scale `W` inversely with branching factor and check `time.perf_counter() < deadline` at each depth layer.
  - **State Deduplication:** Hash states (e.g., Zobrist hash or compact tuple) at each depth so duplicate paths don't crowd out the beam.

```python
def beam_search(root, expand_fn, eval_fn, width: int, max_depth: int, deadline: float):
    beam = [(eval_fn(root), root, [])]  # (score, state, action_seq)
    for _ in range(max_depth):
        if time.perf_counter() > deadline:
            break
        candidates = []
        for _, state, path in beam:
            for action, next_state in expand_fn(state):
                candidates.append((eval_fn(next_state), next_state, path + [action]))
        if not candidates:
            break
        candidates.sort(key=lambda x: x[0], reverse=True)
        beam = candidates[:width]
    return beam[0][2] if beam else []
```

## 2. Minimax & Alpha-Beta Pruning
- **What it is:** Exact 2-player zero-sum adversarial search alternating `MAX` (you) and `MIN` (opponent), pruning branches where `alpha >= beta`.
- **Best For:** 2-player turn-based board/grid games (*Shobu*, *Ataxx*, *Brandubh*, *Minishogi*).
- **Pro-Tips:**
  - **Iterative Deepening:** Search depth `1, 2, 3, ...` inside a `deadline` guard so you always have a completed depth-`d` move if time expires mid-depth-`d+1`.
  - **Move Ordering:** Evaluate captures, winning moves, or previous-iteration best moves first—good move ordering makes Alpha-Beta prune up to $\sqrt{B^D}$ nodes.
  - **Simultaneous-Turn Adaptation:** Order moves as `(my_move, opp_best_response)` (worst-case / maximin) or use Paranoid/MCTS for 3–4 player FFA.
