# Archetype 3 — Multi-Agent Squads & Economy Pipelines

- **Representative Problems:** *SnakeByte*, *Spider Attack*, *Ants*, *Code4Life*, *Soak Overflow*
- **Typical Constraints:** `2–10+` controlled units per player, `50–100 ms` per turn, semicolon-separated `;` or multi-line commands, mixed economy + combat objectives.

## Core Mechanics & Pitfalls
1. **Dogpiling:** Without coordination, all units greedily target the same closest resource/enemy, wasting turns.
2. **Economy vs. Tempo:** Spending early turns on production (eggs in *Ants*, recyclers in *Keep Off The Grass*, expertise in *Code4Life*) compounds mid-game strength, but over-investing loses to an early rush.
3. **Invalid Coordinates / Obstacles:** Moving onto cover (`Soak Overflow` `tileType != 0`) or walls wastes moves or eliminates the bot.
4. **Corner-Dependent Coordinates:** Maps may spawn you at `(0, 0)` or `(W, H)` (*Spider Attack*); never hardcode absolute coordinates—derive anchors from `base_pos`.

## Proven Solution Progression
1. **Level 1 (Target Splitting & Reservation):**
   - Maintain `claimed_targets` across your squad and `occupied_next_cells` for movement collision avoidance (*SnakeByte* beat `boss` `5` vs `0`).
   - Split multi-unit stacks across adjacent targets (`adj[i % len(adj)]`).
2. **Level 2 (Phase-Weighted & Threat-Tier Policies):**
   - **Threat-Tier Sort:** Prioritize `(threat_to_base, near_base, distance)` (*Spider Attack*).
   - **Phase Weighting:** Boost growth resources (`2.2x` on eggs for first `20` turns) before pivoting to scoring (*Ants* beat `boss` `480` vs `90`).
   - **Priority FSM:** Always drain completion-ready items (`LABORATORY`) before gathering new inputs (*Code4Life* beat `boss` `77` vs `21`).
3. **Level 3 (Legend-Tier Search):**
   - **Bipartite / Hungarian Assignment** (or greedy marginal-gain assignment) over `(unit, task)` pairs, combined with **Simulated Annealing / Hill Climbing** over joint squad actions within the `40 ms` budget.
