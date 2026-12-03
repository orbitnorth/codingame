# Technique 6 — Iterative Deepening, Zobrist Hashing & Bitboards

Transforms a baseline [Minimax / Alpha-Beta](02_beam_search_and_minimax.md) search from depth `2–3` into depth `6–10+` inside a strict `40 ms` turn budget ([Concept 2](../concepts/02_simulation_speed_and_time_budget.md)).

---

## 1. Iterative Deepening (ID) + Aspiration Windows
- **Anytime Depth Loop:** Search `depth = 1, 2, 3, ...` under a `DeadlineGuard` (targeting `35–40 ms` for a `50 ms` limit, checking clock only every `128` nodes via `(nodes & 127) == 0`).
- **Golden Rule (Never Use Incomplete Root Results Blindly):**
  - Always store `best_move` from the **last fully completed depth `d`**.
  - If time expires mid-depth `d + 1`, **discard the partial depth `d + 1` search** and play `best_move` from depth `d`! A partially searched root can easily miss a refutation on an unexamined branch and blunder a forced loss. (The only exception is finishing root move #1—the previous PV—or confirming a strictly proven mate score.)
- **Aspiration Windows:**
  - Starting at `depth >= 3`, narrow the Alpha-Beta window around the previous depth's score `prev_score`: `[prev_score - delta, prev_score + delta]` (e.g., `delta = 25..50` centipawns/points).
  - If the search fails low (`<= alpha`) or fails high (`>= beta`), widen the failing bound (or re-search with `[-INF, +INF]`). Most turns stay inside the narrow window and prune far more aggressively.

---

## 2. Move Ordering (The 10x Alpha-Beta Multiplier)
Alpha-Beta inspects $O(B^D)$ nodes in worst-case order, but approaches $O(B^{D/2})$ when the strongest move is searched first:

1. **Hash / PV Move (Priority 1):** Best move stored in the Transposition Table for `state_hash` (or the previous depth's principal variation move).
2. **Tactical / Capture / Winning Moves (Priority 2):** Immediate wins, captures, or high-value actions sorted by static gain (e.g., MVV-LVA: `victim_value * 16 - attacker_value`).
3. **Killer Moves (Priority 3):** Two quiet moves per ply (`killer[depth][0]`, `killer[depth][1]`) that most recently caused a `beta` cutoff at that same `depth`.
4. **History Heuristic (Priority 4):** Quiet moves indexed by `history[from][to]` (or `history[player][action_id]`), incremented by `depth * depth` whenever a quiet move causes a `beta` cutoff.

---

## 3. Transposition Tables (TT) & Zobrist Hashing
In grid and board games, different move orders reach identical positions. Caching evaluated states avoids re-searching whole subtrees.

### Zobrist Hashing (`uint64_t`)
- Precompute deterministic `64`-bit random integers at Turn 1 (e.g. `ZobristTable` in [algorithms_snippets.py](../templates/algorithms_snippets.py)):
  - `piece_key[cell][piece_type]`
  - `side_key` (XORed when side-to-move changes)
  - Optional extra keys (`castling`, `cooldown_bucket`, `ko_cell`)
- **Incremental `O(1)` Update:** When moving a piece from `a` to `b`, update `h ^= piece_key[a][p] ^ piece_key[b][p] ^ side_key` inside `make_move` / `unmake_move` instead of hashing the entire board from scratch.

### Fixed-Size TT & Bound Flags
- Never let a Python `dict` or C++ `unordered_map` grow unboundedly across deep searches (memory spikes trigger container OOM or GC pauses).
- Allocate a **fixed power-of-2 table** (`TT_SIZE = 1 << 20` in C++ or `1 << 16` in Python) and index with a bitmask: `idx = h & (TT_SIZE - 1)`.
- Store `(key64, depth, score, flag, best_move)` where `flag` is one of:
  - `EXACT`: True minimax value (`alpha < score < beta`).
  - `LOWERBOUND`: Beta cutoff occurred (`score >= beta`); use if `score >= beta` (`alpha = max(alpha, score)`).
  - `UPPERBOUND`: Failed low (`score <= alpha`); use if `score <= alpha` (`beta = min(beta, score)`).
- Only reuse a stored `score` when `entry.key64 == h` and `entry.depth >= remaining_depth`; **always** use `entry.best_move` for move ordering even if `entry.depth < remaining_depth`!

---

## 4. Bitboards & Undo-Move State Mutation
When you need `50,000+` nodes/turn (especially in C++ via [cpp_bot_template.md](../templates/cpp_bot_template.md)), replace object/vector cloning with **bitboards + undo records**:

### Bitboard Packing (`uint64_t`)
- Grids with `<= 64` cells (`8×8` *Ataxx*/*Othello*, `4×4`×4 *Shobu*, `7×7` *Brandubh*) fit in **one `uint64_t`** per piece/player/wall mask.
- Larger grids (e.g., `15×15` = 225 cells) pack into fixed `std::array<uint64_t, 4>` words.
- **1-Cycle Operations (C++17):**
  - Iterate set bits: `while (bb) { int sq = __builtin_ctzll(bb); bb &= bb - 1; ... }`
  - Count pieces/mobility: `__builtin_popcountll(bb)`
  - Neighbor shifts on width-`W` grid: mask edges (`~FILE_A`, `~FILE_H`) before bit-shifting (`<< 1`, `>> 1`, `<< W`, `>> W`) so pieces cannot wrap across rows!

### Undo Stack Instead of `deepcopy`
```cpp
struct Undo {
    uint64_t prev_hash;
    uint64_t prev_p0, prev_p1;
    int prev_score;
};
// make_move(): push Undo, XOR/mutate bitboards & hash in place
// unmake_move(): restore from Undo in O(1) — zero heap allocations!
```
In Python, prefer mutating small flat lists/ints and restoring saved values (or packing immutable tuples) rather than `copy.deepcopy`, which is `20–50x` slower inside search loops.

---

## Related Notes & Templates
- [Technique 2 — Beam Search & Minimax (Alpha-Beta Pruning)](02_beam_search_and_minimax.md)
- [Concept 2 — Simulation Speed, `50 ms` Budgets & Time Management](../concepts/02_simulation_speed_and_time_budget.md)
- [C++17 Bot Starter Template](../templates/cpp_bot_template.md)
- [algorithms_snippets.py](../templates/algorithms_snippets.py) (`ZobristTable`, `beam_search`)
