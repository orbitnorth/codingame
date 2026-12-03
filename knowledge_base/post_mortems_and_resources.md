# Post-Mortems & High-Signal Resources for ODC Champions 2026

> **Verification & Non-Duplication Policy:** Every URL below was live-verified (`HTTP 200`, non-SPA content confirmed) on **2026-12-03**. This catalog deliberately excludes `Coac/FantasticBits`, `tomalard`, the 14 existing CodinGame puzzle URLs, and the 8 external competitions already documented in `ODC_SIMILAR_PROBLEMS_AND_HISTORY.md` and `01_`–`14_`.

---

## 1. CodinGame Legend & Top-Rank Bot Programming Post-Mortems

### 1.1 Fall Challenge 2020 — #1 Winner Post-Mortem
- **Title & Verified URL:** [Fall Challenge 2020 — A Post-Mortem by pb4](https://github.com/pb4git/Fall-Challenge-2020) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** `pb4` — **Rank #1 (Winner / Legend)** out of 7,000+ participants in CodinGame Fall Challenge 2020 (resource-brewing / potion crafting, simultaneous turns).
- **Non-Duplication Note:** Introduces hybrid **Beam Search + DUCT** phase splitting and empirical local-arena ELO ablation data absent from `01_`–`14_` and `techniques/02`–`07`.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Phase-split your search:** Use `duct_search` for the noisy 6-turn opening (`+60 ELO`) and end-game (`+25 ELO`), and `beam_search` for deterministic mid-game economy.
  - **Test beam width vs. depth empirically:** Widening beam from `400` to `600` at shallower depth actually **lost `-15 ELO`**; above ~30k simulations, move quality beat raw speed (`0 ELO` gain from doubling time).
  - **Gate with local ELO:** Measure every change in a local arena before submitting (`+200 ELO` accumulated systematically over 5 days).

### 1.2 Ocean of Code — #1 Winner Post-Mortem
- **Title & Verified URL:** [Ocean of Code — A Post-Mortem by pb4](https://github.com/pb4git/Ocean-of-code) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** `pb4` — **Rank #1 (Winner / Legend)** in CodinGame Ocean of Code (March–April 2020, hidden-location submarine duel).
- **Non-Duplication Note:** Goes well beyond `13_ocean_of_code` (Bayesian belief tracking) by detailing staged tactical architecture and dual-tracker opponent modeling.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Decompose orthogonal trade-offs into sequential steps:** Combining space-preservation, stealth, mine avoidance, and attack into one monolithic greedy score failed repeatedly; separate into (1) safe navigation, (2) damage opportunity, and (3) retaliation check.
  - **Dual tracker ("respect the opponent"):** Track both what you know about the opponent *and* what the opponent can deduce about your position so you can exploit or break their belief set.

### 1.3 Wondev Woman — #2 Legend Post-Mortem
- **Title & Verified URL:** [Agade Wondev Woman Postmortem](https://github.com/Agade09/Agade-Wondev-Woman-Postmortem) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** `Agade` (`Agade09`) — **Rank #2 (Legend)** in CodinGame Wondev Woman (grid movement/building with fog-of-war).
- **Non-Duplication Note:** Adds fog-of-war deduction inside Alpha-Beta search, pawn-permutation symmetry pruning, and evaluation caching absent from `archetypes/04` and `techniques/06`.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Place hidden enemies in plausible deduced cells (`+85%` winrate):** Never delete invisible opponent units from your search state; infer candidate cells from state mutations (e.g., adjacent built tiles) and place them on a valid deduced position.
  - **Replace naive BFS with Voronoi territory eval:** Checking replays showed strong bots shoving opponents into corners; switching to Voronoi + accessible-neighbor count unlocked Legend podium play.
  - **Prune symmetric unit pairs & cache eval:** When pawn IDs are symmetric, canonicalize states and cache expensive `eval` components across tree nodes.

### 1.4 Code of Kutulu — #2 Legend Post-Mortem
- **Title & Verified URL:** [Agade Code of Kutulu Postmortem](https://github.com/Agade09/Agade-Code-of-Kutulu-Postmortem) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** `Agade` (`Agade09`) — **Rank #2 (Legend)** in CodinGame Code of Kutulu (4-player simultaneous survival FFA).
- **Non-Duplication Note:** Provides real-world failure analysis of Paranoid Minimax in 4-player FFA and differential simulator debugging absent from `14_tron_battle` and `techniques/02`.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Beware Paranoid Minimax in 3–4 player FFA:** Depth-8 Paranoid only sees **2 turns ahead** in 4-player simultaneous games and assumes all 3 opponents cooperate against you; prefer MaxN, heuristic rollouts, or pruned `duct_search`.
  - **Differential-check opponent transitions:** Verify your local simulator by asserting that *every player's* predicted next-turn position matches next-turn `stdin` (catching spawn/despawn off-by-one bugs early).

### 1.5 Spring Challenge 2026 (Troll Farm) — #3 Legend Post-Mortem
- **Title & Verified URL:** [My post mortem for the codingame Spring Challenge 2026](https://yannmoisan.com/spring-challenge-2026-postmortem.html) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** Yann Moisan — **Rank #3 (Legend) / 2,022** in CodinGame Spring Challenge 2026 (Scala, multi-agent economy & tree harvesting).
- **Non-Duplication Note:** Contributes explicit throughput-per-turn formulas, threshold-rush early-game objectives, and opponent-shack resource denial absent from `06_ants` and `archetypes/03`.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Score jobs by true round-trip throughput:** Rank targets using `min(yield, carry_remaining) / (travel_turns + work_turns + return_turns)` with `math.ceil` for fractional movement/work turns.
  - **Gate early-game expansion by exact resource thresholds:** Only detour for a second unit/upgrade if round-trip collection beats the break-even turn window; otherwise switch immediately to denial near the opponent's base.

### 1.6 Winter Challenge 2024 (Cellularena) — #99 Legend Post-Mortem
- **Title & Verified URL:** [My post mortem for the codingame Winter Challenge 2024](https://yannmoisan.com/winter-challenge-2024.html) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** Yann Moisan — **Rank #99 (Legend) / 3,900** in CodinGame Winter Challenge 2024 (~1,000 LOC Scala).
- **Non-Duplication Note:** Complements `09_cellularena` by demonstrating when a **1-ply Cartesian candidate evaluator** beats noisy deep search and documenting container-profiling timeout fixes.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Know when 1-ply rich heuristics win in 6–7h contests:** Enumerating `(valid_cell × action_type × direction)` with distance-tiered tactical bonuses (e.g., distance-1 kill vs distance-2/3 lane block) avoids simulator bugs under tight `50 ms` limits.
  - **Profile hot data structures:** Replacing a high-allocation `Set` with a flat `List`/array eliminated `50 ms` turn timeouts immediately.

### 1.7 Summer Challenge 2024 (Olymbits) — #172 Legend Post-Mortem
- **Title & Verified URL:** [My post mortem for the codingame Summer Challenge 2024](https://yannmoisan.com/summer-challenge-2024.html) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** Yann Moisan — **Rank #172 (Legend)** in CodinGame Summer Challenge 2024 (~500 LOC Scala, 4 simultaneous mini-games).
- **Non-Duplication Note:** Covers multi-objective product-scoring balancing (`1 / current_points`), flat integer-encoded depth-6 array search (`4^6 = 4096`), and end-of-game opponent locking.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Balance multiplicative/product scores dynamically:** Weight each sub-objective inversely to current score (`1 / (current_score + 1)`) so lagging objectives receive priority automatically.
  - **Index small-branching fixed-depth search in flat arrays:** When branching factor `B = 4` and depth `D = 6`, encode paths as integers `0..4095` in a flat array for zero-allocation search, adding exact opponent simulation only on final turns.

### 1.8 Spring Challenge 2021 (Tororo) & Code Royale — Legend Post-Mortems (`cgPostMortem`)
- **Title & Verified URL:** [devYaoYH/cgPostMortem (`Tororo.md`, `Code_Royale.md`, and 5 more Legend post-mortems)](https://github.com/devYaoYH/cgPostMortem) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** `devYaoYH` (`Kodle`) — **Legend (#46 Wondev Woman, #55 Code Royale)** across 7 CodinGame contests.
- **Non-Duplication Note:** Adds bitboarding + Zobrist + decayed `WAIT`-rollout approximations (`Tororo.md`) and Delaunay-triangulation macro adjacency (`Code_Royale.md`) absent from `01_`–`14_`.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Fast approximate rollouts beat naive random playouts:** In economy/cooldown games, a `WAIT`-policy rollout with `0.95^day` discount evaluates long-term board value in microseconds (`Tororo.md`).
  - **Precompute sparse spatial graphs on Turn 1:** For continuous-map node games (*Code Royale*), compute Delaunay/k-NN adjacency once on Turn 1 to drive macro expansion (`Code_Royale.md`).

### 1.9 Coders Strike Back — Nash-DQN Reinforcement Learning Article
- **Title & Verified URL:** [Mastering a Pod Racing AI Competition with Nash-DQN](https://github.com/pb4git/Nash-DQN-CSB-Article) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** `Agade` & `pb4` — **Rank #1 (95%+ winrate)** on the permanent *Coders Strike Back* ladder.
- **Non-Duplication Note:** Documents self-play value-network / Nash policy design in continuous physics games, distinct from `01_mad_pod_racing`'s PD/drift baseline.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Exploit symmetric feature normalization & value backup:** While training a full DQN is impractical inside a 6h ODC qualifier, encoding opponent-relative features (`dx, dy, dvx, dvy`) and keeping a tiny linear/MLP `eval` tuned offline via `spsa_optimize` captures most of the tactical advantage without search overhead.

### 1.10 CodeBusters & Smash the Code — Legend Tactical/Playout Post-Mortems
- **Title & Verified URL:** [CodinGame – CodeBusters](https://www.bondorandras.com/codingame-codebusters/) & [CodinGame – Smash the Code](https://www.bondorandras.com/codingame-smash-the-code/) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** András Bondor — **Legend (#114 / 1,979, Legend 114/125)** in CodeBusters; Legend/Gold playout analysis in Smash the Code.
- **Non-Duplication Note:** Contrasts a hierarchical policy-plus-FSM architecture (CodeBusters fog-of-war) with dual counterfactual playouts ("no-interference" vs "worst-case attack" in Smash the Code).
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Separate macro policy from unit micro FSM:** Choose a squad-level mode (explore / camp / escort) first, then let each unit run a deterministic priority FSM (`CodeBusters`).
  - **Run dual-scenario rollouts when opponent attacks are predictable:** Evaluate candidate plans both assuming no attack and assuming peak enemy disruption (`Smash the Code`).

### 1.11 Hypersonic — Bomberman League-Transition Post-Mortem
- **Title & Verified URL:** [A postmortem for Hypersonic (Codingame AI Contest)](https://www.ankursheel.com/blog/hypersonic-codingame-ai-contest-postmortem) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** Ankur Sheel — Global Rank 721 / 2,715 (Silver), C++ contest post-mortem.
- **Non-Duplication Note:** Specifically documents the exact failure modes of rushing submissions without updating simulator physics and missing early turn-timer profiling.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Add a millisecond `DeadlineGuard` from Turn 0:** Profiling turn budget early removes the fear of adding lookahead search later.
  - **Mirror every blocking/chain-reaction rule before scoring:** Omitting line-of-sight blockers in local state simulation invalidates every downstream bomb/attack evaluation.

---

## 2. CodinGame Optimization Challenge & Optimization Puzzle Post-Mortems

### 2.1 The Accountant — Optimization Contest Post-Mortem (`100 ms` Turn-Based)
- **Title & Verified URL:** [A postmortem for The Accountant (Codingame AI Contest)](https://www.ankursheel.com/blog/accountant-codingame-ai-contest-postmortem) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** Ankur Sheel — **Global Rank 210 / 2,934** (Top 8%, C++) in Warner Bros. *The Accountant* 24h Optimization Challenge.
- **Non-Duplication Note:** First dedicated Optimization Challenge post-mortem in the knowledge base, highlighting hidden-validator blindness, rounding-rule traps, and single-file C++ bundling.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Build a local benchmark suite immediately:** Hidden validators return zero replay logs on why score dropped; rely on `opt_bench.py` against local cases rather than burning API submits.
  - **Verify `floor` / `ceil` / `round` / `trunc` parity on Turn 1:** One rounding mismatch breaks multi-step trajectory planners against validators.
  - **Bias MCTS / random search toward high-value objectives:** Uniform random MCTS underperformed a shallow decision tree; weight rollouts by the true scoring formula (e.g., saving 100-pt data points over ammo).

### 2.2 Code vs Zombies — Rule-Set Trap vs. Combo-Exploiting MCTS
- **Title & Verified URL:** [CodinGame – Code vs Zombies](https://www.bondorandras.com/codingame-code-vs-zomies/) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** András Bondor — **Global Rank 441 / 3,963** (24h Optimization Challenge).
- **Non-Duplication Note:** Exposes the classic optimization-contest trap where intuitive "human-like" heuristics lose badly to objective-aligned Monte Carlo sequence search.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Optimize the exact scoring formula, not the theme:** In *Code vs Zombies*, Fibonacci multi-kill combos (`humans^2 * 10 * Fib(k+2)`) made sacrificing all but 1 human to herd zombies score far higher than saving everyone.
  - **Use random-restart / Monte Carlo rollout sequences (`rhea_search` / `mcts_uct`):** Sampling multi-step action sequences through a fast exact simulator discovers non-obvious combo setups automatically.

### 2.3 Code vs Zombies — Top-1% C Optimization Solution (#33 / 5,061)
- **Title & Verified URL:** [cpiemontese/code-vs-zombies](https://github.com/cpiemontese/code-vs-zombies) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** `cpiemontese` (`BombayAGoGo`) — **Rank #33 / 5,061 (Top 0.7%)** on CodinGame *Code vs Zombies* optimization leaderboard.
- **Non-Duplication Note:** Concrete top-1% implementation in C demonstrating low-overhead rollout throughput in a turn-based optimization puzzle.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Strip allocation overhead for maximum rollout throughput:** Flat C/C++ arrays inside `DeadlineGuard` let a simple randomized sequence search explore orders of magnitude more trajectories per `100 ms` turn than object-heavy solvers.

### 2.4 Code of the Rings — Constructive + Bounded Lookahead Optimization
- **Title & Verified URL:** [CodinGame – Code of the Rings](https://www.bondorandras.com/code-of-the-rings-a-codeingame-competition/) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** András Bondor — 24h single-shot Optimization Challenge (minimize Brainfuck-style instruction length).
- **Non-Duplication Note:** Covers **one-shot static optimization** (instruction-count minimization) rather than turn-by-turn games.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Ship a clean greedy baseline first, then tune lookahead width/depth empirically:** Moving from pure greedy (`6,003` instructions) to a tiny bounded lookahead (`top 3` candidates × `1` step ahead) beat deeper lookahead (`5 × 5`), which degraded solution quality on horizon noise.

### 2.5 There is No Spoon — Weighted Constraint Ordering in 4-Hour Optimization
- **Title & Verified URL:** [CodinGame – There is no spoon](https://www.bondorandras.com/there-is-no-spoon-codingame-programming-contest/) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** András Bondor — 4-hour CodinGame Optimization Contest (Hashiwokakero / Bridges constraint puzzle).
- **Non-Duplication Note:** Directly mirrors ODC's short **3-hour Semi-final** time pressure on a constraint-satisfaction optimization puzzle.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Order constrained variables first (MRV / demand weighting):** Naive top-left greedy scanning failed half the testcases; weighting nodes by neighbor demand + required degree resolved forced bridges immediately.
  - **Reserve time for backtracking/repair:** In a 3–4h window, pair fast constraint propagation with anytime backtracking/LNS rather than settling for an incomplete greedy pass (Tier-1 completion rate comes first).

### 2.6 Mars Lander — Genetic Algorithm Trajectory Optimization
- **Title & Verified URL:** [a-biad/codinggame-mars-lander](https://github.com/a-biad/codinggame-mars-lander) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** `a-biad` — C++ Genetic Algorithm trajectory solver for CodinGame *Mars Lander* (continuous-physics optimization puzzle).
- **Non-Duplication Note:** Complements `01_mad_pod_racing` by focusing on single-agent continuous control under strict fuel-minimization objectives.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Evolve continuous control schedules in Turn-1 or rolling windows (`rhea_search`):** Chromosome genes encode `(delta_angle, delta_thrust)` over a finite horizon, scored by soft terminal constraints (landing zone, upright angle, safe velocity) + remaining fuel.

### 2.7 SameGame — Beam Search & Optimization Reference Implementations
- **Title & Verified URL:** [SlicedPotatoes/CodinGame](https://github.com/SlicedPotatoes/CodinGame) & [acatai/SameGame (Official Puzzle Reference)](https://github.com/acatai/SameGame) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** `SlicedPotatoes` (C++ optimization solutions including *SameGame* Beam Search) & `acatai` (SameGame puzzle author repo).
- **Non-Duplication Note:** Demonstrates one-shot / multi-turn grid-clearing optimization (`SameGame`), where `chokudai_search` or Beam Search with state-deduplication (`Zobrist64` / `state_key`) dominates greedy clearing.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Deduplicate transposed states in Beam/Chokudai Search:** Many move sequences produce identical grids; hashing states (`state_key` / Zobrist) prevents wasting beam slots on duplicate boards.
  - **Use Turn-1 precomputation in deterministic multi-turn optimization:** Solve the entire puzzle in Turn 1 (`850 ms`–`1000 ms`) and replay moves in `< 1 ms` per turn.

---

## 3. Past ODC / Regional / French-Language CodinGame Contest Write-Ups

- **Verified Negative Result for Past ODC Champions Write-Ups (`2026-12-03`):** Targeted web searches across GitHub, Medium, LinkedIn, Zeste de Savoir, Developpez.com, and French developer blogs for `"Orange Digital Center Champions"` / `"ODC Champions"` paired with `"post-mortem"`, `"writeup"`, `"retour d'expérience"`, or `"solution"` returned **zero public technical post-mortems or solution repositories** beyond the gated hackathon links, news/YouTube recaps, and single participant repo (`moustaphaotf.github.io`) already audited in `ODC_SIMILAR_PROBLEMS_AND_HISTORY.md`.
- **Verified Finding on French-Language / Francophone CodinGame Community Write-Ups:** Prominent French and francophone Legend competitors (e.g., `pb4`, `Agade`, `Yann Moisan`, `Rémi Coulom`) publish almost exclusively in English for the international CodinGame audience—all verified above (`pb4git/*`, `Agade09/*`, `yannmoisan.com/*`, and `remi-coulom.fr/CLOP/` below). Keep your agentic/team prompts and post-contest notes ready in English/French, and log your own ODC 2026 testcases locally since no public ODC archive exists.

---

## 4. High-Signal Search, Tuning & Local Arena Frameworks / Repositories

### 4.1 RHEA & NTBEA Parameter-Optimized Forward Planning
- **Title & Verified URL:** [Rolling Horizon Evolutionary Algorithms for General Video Game Playing (arXiv:2003.12331)](https://arxiv.org/abs/2003.12331) & [rdgain/ExperimentData (`NTBEA-RHEA-2019`)](https://github.com/rdgain/ExperimentData/tree/NTBEA-RHEA-2019) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** Raluca D. Gaina, Sam Devlin, Simon M. Lucas, Diego Pérez-Liébana (IEEE Transactions on Games, 2020/2021).
- **Non-Duplication Note:** Canonical RHEA survey & benchmark absent from `techniques/04`, detailing shift-buffer warm starts, `1+1 EA` vs population GA, and bandit-based mutation.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Prefer `1+1 EA` (`pop_size=1`) + shift-buffer (`shift_prev`) for `40 ms` turns:** In tight per-turn budgets, evaluating many mutations of one shifted horizon sequence beats wide populations; see `rhea_search` in `advanced_algorithms.py` and `cg::rhea_search` in `cpp_advanced_algorithms.hpp`.

### 4.2 Diversified Late Acceptance Search (LAHC / DLAS)
- **Title & Verified URL:** [Diversified Late Acceptance Search (arXiv:1806.09328)](https://arxiv.org/abs/1806.09328) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** Majid Namazi, Conrad Sanderson, M.A. Hakim Newton, M.M.A. Polash, Abdul Sattar (2018).
- **Non-Duplication Note:** Introduces LAHC and its improved DLAS variant—single-parameter local search outperforming un-tuned Simulated Annealing in short contests.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Drop cooling schedules under 3h contest pressure:** Use `late_acceptance_hill_climbing` (`history_len = 50..200`) when SA `t0/t1` scaling is hard to calibrate across hidden validators of different scales.

### 4.3 Adaptive Large Neighborhood Search (`N-Wouda/ALNS`)
- **Title & Verified URL:** [N-Wouda/ALNS](https://github.com/N-Wouda/ALNS) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** Niels Wouda — Reference open-source Python ALNS framework (based on Ropke & Pisinger's Ruin-and-Recreate / ALNS).
- **Non-Duplication Note:** Supplies clean operator-selection patterns (roulette-wheel weights over multiple destroy/repair operators) absent from `techniques/04`.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Use Ruin-and-Recreate when small swaps get stuck:** In routing/packing/scheduling Optimization puzzles, destroying 15–30% of elements (worst-cost or spatially clustered) and repairing greedily (`large_neighborhood_search`) leaps out of deep local optima.

### 4.4 Chokudai Search (Anytime Iterative Beam Search)
- **Title & Verified URL:** [Chokudai Search Presentation (SlideShare)](https://www.slideshare.net/chokudai/chokudai-search-23234124) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** Naohiro Takahashi (`chokudai`, AtCoder founder) — Standard anytime tree search for AtCoder Heuristic Contests & CodinGame optimization.
- **Non-Duplication Note:** Replaces fixed-width single-pass `beam_search` with anytime cyclic multi-depth expansion (`chokudai_search`).
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Never guess beam width `W` ahead of time:** Run `chokudai_search` with `beam_width = 1..4` per pass until `DeadlineGuard` expires—automatically scaling search breadth to whatever CPU speed and validator size you face.

### 4.5 Local CodinGame Arenas (`cg-brutaltester`, `new-cg-brutaltester`, `psyleague`, `cg-local-app`)
- **Title & Verified URL:** [dreignier/cg-brutaltester](https://github.com/dreignier/cg-brutaltester), [Akadine/new-cg-brutaltester](https://github.com/Akadine/new-cg-brutaltester), [FakePsyho/psyleague](https://github.com/FakePsyho/psyleague), [jmerle/cg-local-app](https://github.com/jmerle/cg-local-app) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** `dreignier`, `Akadine` (C++20 low-overhead fork), `FakePsyho` (Marathon/CodinGame Legend), and `jmerle` (IDE sync).
- **Non-Duplication Note:** Enables true multi-bot local matchmaking against open-source referees/simulators (complementing `local_arena.py`'s single-bot `bench` & `stats` gate).
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Run multi-threaded local leagues:** Once your simulator or referee binary works, run hundreds of games locally with `psyleague` or `new-cg-brutaltester` before burning CodinGame's `test_games` or `submits` quotas.

### 4.6 Fastchess & SPRT (Sequential Probability Ratio Test)
- **Title & Verified URL:** [Disservin/fastchess](https://github.com/Disservin/fastchess) & [Chess Programming Wiki — SPRT](https://www.chessprogramming.org/Sequential_Probability_Ratio_Test) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** `Disservin` (`fastchess`, C++17 high-concurrency test runner) & ChessProgramming Wiki (`SPRT` specification).
- **Non-Duplication Note:** Adds sequential early-stopping hypothesis testing (`H0: elo=0` vs `H1: elo=+15`) alongside `local_arena.py stats`'s fixed-sample Wilson CI.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Stop A/B tests early on clear wins/losses:** Using SPRT bounds (`alpha = 0.05, beta = 0.05`) avoids wasting local or API games on clearly broken or clearly dominant patches.

### 4.7 Bitboards Reference
- **Title & Verified URL:** [Chess Programming Wiki — Bitboards](https://www.chessprogramming.org/Bitboards) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** Chess Programming Wiki community technical reference.
- **Non-Duplication Note:** Complements `techniques/06` with bit-manipulation idioms (`pop_lsb`, edge-wrapping masks, SWAR population counts) implemented portably in `cpp_advanced_algorithms.hpp`.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Pack `<= 64` cell boards into `uint64_t`:** Use `cg::popcount64`, `cg::ctz64`, and `cg::pop_lsb` (MSVC + GCC portable) to iterate active pieces and compute flood-fills in single-digit CPU cycles.

### 4.8 Automated Parameter Tuners (`SPSA`, `Optuna`, `pycma`, `CLOP`)
- **Title & Verified URL:** [JHU/APL SPSA (James C. Spall)](https://www.jhuapl.edu/spsa/) | [Chess Programming Wiki — SPSA](https://www.chessprogramming.org/SPSA) | [optuna/optuna](https://github.com/optuna/optuna) | [CMA-ES/pycma](https://github.com/CMA-ES/pycma) | [CLOP — Rémi Coulom](https://www.remi-coulom.fr/CLOP/) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** James C. Spall (SPSA), ChessProgramming Wiki (SPSA in games), Preferred Networks (Optuna TPE), Nikolaus Hansen (`pycma`), Rémi Coulom (CLOP).
- **Non-Duplication Note:** Supplies the mathematical & software foundations for offline automated weight tuning missing from `concepts/01`–`05`.
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Use `spsa_optimize` inside 3–6h contests:** Requires only **2 evaluations per step** regardless of parameter count $d$, needing zero pip dependencies (`advanced_algorithms.py`).
  - **Use Optuna/CMA-ES/CLOP pre-contest or on multi-core workstations:** Optuna handles discrete+continuous search choices; `pycma` shines on correlated continuous weights; CLOP fits noisy binary win/loss game outcomes.

### 4.9 Google OR-Tools CP-SAT Solver (Offline Oracle & Pre-Analysis)
- **Title & Verified URL:** [google/or-tools](https://github.com/google/or-tools) & [OR-Tools CP-SAT Solver Docs](https://developers.google.com/optimization/cp/cp_solver) (`HTTP 200`, verified `2026-12-03`)
- **Author / Rank / Contest Context:** Google Operations Research team — Industry-standard Constraint Programming / SAT / MIP solver.
- **Non-Duplication Note:** Establishes exact offline benchmarking for Optimization rounds (explicitly noting CodinGame's submission sandbox does **not** include third-party packages like `ortools`).
- **Concrete ODC 2026 Actionable Takeaways:**
  - **Measure your heuristic's optimality gap locally:** In Semi-final Optimization, feed IDE testcases into local `ortools` CP-SAT (`< 50` lines of Python) to compute true optimal scores on small/medium instances—telling you immediately whether you are `0.5%` or `25%` away from optimal!
