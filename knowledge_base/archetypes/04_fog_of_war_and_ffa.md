# Archetype 4 — Fog-of-War, Hidden Info & Free-for-All (FFA)

- **Representative Problems:** *Ocean of Code*, *Seabed Security*, *Tron Battle* (2–4p FFA), *Unleash the Geek*
- **Typical Constraints:** Partial observability (radar blips, sonar, public opponent order logs), push-your-luck carry/deposit mechanics, or `3–4` player FFA TrueSkill matchmaking.

## Core Mechanics & Pitfalls
1. **Information Leakage & Belief Collapse:** In hidden-location games (*Ocean of Code*), every public `MOVE`, `SURFACE`, `TORPEDO`, or `SILENCE` leaks constraints—failing to track them wastes free information, while failing to reset on empty `opp_cands` causes crashes.
2. **Push-Your-Luck Risk:** Carrying unbanked points (*Seabed Security* scans) into hazard zones risks losing everything on a single hit.
3. **FFA Kingmaking & Survival:** In 3–4 player FFA (*Tron Battle*), 1v1 aggressive trades help the 3rd/4th players rank higher; survival and avoiding 2-front wars matter more than chasing one opponent.

## Proven Solution Progression
1. **Level 1 (Belief Set & Risk Thresholds):**
   - **Exact Bayesian Candidate Set (`opp_cands`):** Initialize with all valid cells; apply set-filtering per opponent action (`MOVE` shift, `SURFACE` sector filter, `TORPEDO` range filter, `SILENCE` 0..4-step expansion). Fire when `len(opp_cands)` is concentrated.
   - **Banking Threshold:** Deposit/surface whenever `len(pending_items) >= 3` or no uncollected targets remain (*Seabed Security* beat `boss` `72` vs `20`).
2. **Level 2 (Information Gain & Stealth):**
   - Track your *own* ambiguity set (`my_cands`) from the opponent's perspective to decide when `SILENCE` or decoy moves maximize uncertainty.
   - Gate expensive vision/light abilities (`light = 1`) on resource thresholds (`battery >= 5`) and high-value zones.
3. **Level 3 (Legend-Tier Search):**
   - **Determinization (PIMC — Perfect Information Monte Carlo):** Sample `K` consistent hidden states from the Bayesian belief set, run fast MCTS/Alpha-Beta on each, and pick the move with highest average/worst-case value.
