# Technique 4 — Simulated Annealing (SA) & Genetic Algorithms (GA)

## When to Use
- **Continuous physics & trajectory optimization** (*Mad Pod Racing*, *Fantastic Bits*, *Mars Lander*) or **combinatorial multi-unit action planning** where discrete tree search explodes.

## 1. Genetic Algorithm (Fixed-Horizon Trajectory Evolution)
- **Genome:** A sequence of `H` future actions (e.g., `H = 6` turns of `(delta_angle, thrust)`).
- **Fitness:** Run your exact forward simulator for `H` turns and score the final (and intermediate) states with `eval(state)`.
- **Shift-and-Reuse Trick:** At the start of turn `t+1`, shift the best genome from turn `t` left by 1 (`genome[1:] + [random_gene()]`) to warm-start the population!

## 2. Simulated Annealing (Single-Solution Anytime Optimization)
```python
import math, random, time

def simulated_annealing(init_sol, cost_fn, mutate_fn, deadline: float):
    curr = init_sol
    curr_cost = cost_fn(curr)
    best, best_cost = curr, curr_cost
    t0, t1 = 100.0, 0.1
    start = time.perf_counter()
    total_t = max(1e-6, deadline - start)

    iters = 0
    while True:
        if (iters & 63) == 0:
            now = time.perf_counter()
            if now >= deadline:
                break
            frac = (now - start) / total_t
            temp = t0 * ((t1 / t0) ** frac)
        cand = mutate_fn(curr)
        cand_cost = cost_fn(cand)
        delta = cand_cost - curr_cost  # maximizing; use < 0 if minimizing
        if delta >= 0 or random.random() < math.exp(delta / max(temp, 1e-9)):
            curr, curr_cost = cand, cand_cost
            if curr_cost > best_cost:
                best, best_cost = curr, curr_cost
        iters += 1
    return best
```

## Legend Pro-Tips
- **Delta Evaluation:** Updating only the changed unit/segment instead of recomputing the entire board gives **5–20x more iterations** inside `40 ms`.
- **Warm-Start + Anytime Break:** Seed the initial solution with a strong greedy heuristic so even 0 iterations yields a solid move.
