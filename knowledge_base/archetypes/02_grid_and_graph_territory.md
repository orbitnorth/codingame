# Archetype 2 — Grid & Graph Territory Control

- **Representative Problems:** *Tron Battle*, *Cellularena*, *Keep Off The Grass*, *Ghost in the Cell*, *Coders of the Caribbean*, *Halite I–III*
- **Typical Constraints:** `15×15` to `30×20` 2D/hex grids or `10–30` node weighted graphs, `50–100 ms` per turn, simultaneous or sequential moves.

## Core Mechanics & Pitfalls
1. **Self-Trapping / Dead-Ends:** Greedy expansion into narrow corridors cuts off your own future space.
2. **Simultaneous Collisions:** Two units moving to the same cell or reversing into a neck (`SnakeByte`) can destroy both.
3. **Eliminated Player Cleanup:** In multi-player grid survival (*Tron Battle*), eliminated players (`X0 == -1`) have their trails cleared—failing to remove them causes false obstacle avoidance.
4. **Graph Over-Commitment:** Sending all units from a node leaves it undefended against counter-attacks (*Ghost in the Cell*).

## Proven Solution Progression
1. **Level 1 (Reachability & Degree):**
   - **Flood-Fill BFS:** Count reachable empty cells from each candidate move; break ties by open-neighbor degree (`free_deg`).
   - **Frontier Priority:** Spawn/expand on border tiles adjacent to neutral/enemy cells rather than safe interior tiles.
2. **Level 2 (Voronoi & ROI):**
   - **Voronoi Territory:** Run BFS from your position(s) and multi-source BFS from all opponents; count cells where `dist_me < dist_opp` (*Tron Battle* beat `boss` `100` vs `90` with this).
   - **Graph ROI:** Score target nodes by `(production + c) / ((cost + 1) * (dist + 1))` and keep a minimum garrison behind.
3. **Level 3 (Legend-Tier Search):**
   - **Bitboard / Flat-Array Alpha-Beta or Beam Search** for discrete grids, paired with **Voronoi + Articulation-Point (cut-vertex)** evaluation so your bot never enters a sealed pocket smaller than the opponent's.
