# Archetype 5 — Simultaneous-Turn & Tactical Duels

- **Representative Problems:** *Legends of Code and Magic*, *Ultimate Tic-Tac-Toe*, *Ataxx*, *Shobu*, *Fall Challenge 2020 (Witch's Brew)*, *Spring Challenge 2020 (Pac-Man)*, *Soak Overflow*
- **Typical Constraints:** `1v1` (or multi-unit tactical squads), `50–100 ms` per turn (`1000 ms` turn 1), discrete action sets or `;`-chained multi-actions per turn, `100–200` turn caps.

## Core Mechanics & Pitfalls
1. **Turn-Order & Resolution Order:**
   - Distinguish **alternating-turn** games (*Ultimate Tic-Tac-Toe*, *Ataxx*, *Shobu*) from **simultaneous-turn** games (*Soak Overflow*, *Spring Challenge 2020*, *Fall Challenge 2020*).
   - In simultaneous games, read the exact engine resolution pipeline (for example: `validate -> move -> shoot/throw -> spawn/capture -> score -> check death/win`). Implementing two phases out of order in your local simulator creates phantom mismatches (e.g., shooting from the pre-move cell vs post-move cell, or resolving splash damage before hunker/shield buffs).
2. **Action-Point / Cooldown / Resource-Deck Economy:**
   - Multi-action turns (`MOVE x y;SHOOT id`, `WAIT`, `SPELL`, `BREW`) and chained `k`-action sequences explode the branching factor (`B^k`).
   - Never enumerate raw `(move_cell × target × spell)` Cartesian products directly inside deep search: prune **dominated moves** (e.g., stepping onto cover/walls, shooting an out-of-range or already-lethal target, casting zero-impact buffs) and group turns into `4..10` high-value **macro-actions**.
3. **Draw, Tiebreak & Turn-Cap Rules:**
   - Games with `100` or `200` turn caps (*Soak Overflow*, *Legends of Code and Magic*) often resolve ties by secondary criteria (remaining HP, board territory, resource count, or player-index / last-mover advantage).
   - Explicitly encode turn-cap tiebreaks and mutual-destruction ("suicide draw" / simultaneous zero-HP) rules in your simulator and terminal evaluation so a winning bot does not accidentally trade into a draw—or a losing bot misses a forced draw escape.

## Proven Solution Progression
1. **Level 1 (Priority Rule-Set & Strict Validity Filter):**
   - Filter every candidate action through legality checks (cooldown `== 0`, mana/ammo sufficient, destination `tileType == 0`, range bounds) *before* scoring.
   - Maintain a deterministic priority cascade (e.g., lethal finish / guaranteed objective → high-value AoE / tempo action → safe positioning) plus an unbreakable fallback (`WAIT` / `HUNKER_DOWN` / safe neighbor step) so empty candidate lists never cause `-1` crashes (see [08_soak_overflow](../08_soak_overflow/NOTES.md)).
2. **Level 2 (1-Ply / 2-Ply Maximin or Macro-Action Beam Search):**
   - Build a fast, exact `simulate_turn(state, my_act, opp_act)` function matching engine resolution order.
   - In deterministic resource/combo duels (*Witch's Brew*), run **Beam Search** ([Technique 2](../techniques/02_beam_search_and_minimax.md)) over pruned macro-actions with state deduplication.
   - In adversarial simultaneous duels, evaluate `4..8` candidate macro-actions against `4..8` plausible opponent responses (`maximin` or weighted response score) inside your `40 ms` budget ([Concept 2](../concepts/02_simulation_speed_and_time_budget.md)).
3. **Level 3 (Legend-Tier Search):**
   - **Alternating-Turn Duels:** Use **Iterative-Deepening Alpha-Beta** with move ordering, fixed-size Zobrist transposition tables, and bitboards/undo stacks ([Technique 6](../techniques/06_iterative_deepening_zobrist_and_bitboards.md)).
   - **Simultaneous-Turn Duels:** Upgrade from naive minimax to **DUCT (Decoupled UCT)**, **Regret Matching** over a pruned `M × N` payoff matrix, or **Iterated Best Response (IBR)** paired with lightweight online opponent modeling ([Technique 7](../techniques/07_simultaneous_move_and_opponent_modeling.md)).

## ODC Qualifier Takeaways
- **Verify resolution order on Turn 1:** Test your simulator against 1–2 replay turns early so movement, cooldowns, and damage ordering match the CodinGame referee bit-for-bit.
- **Prune before searching:** Cutting branching factor from `40` raw actions down to `6` smart macro-actions gives `+2` to `+3` extra search plies for free.
- **Guard `stderr` and fallback first:** Compute a valid Level 1 action before starting any search loop so a sudden CPU spike never triggers a timeout loss.
