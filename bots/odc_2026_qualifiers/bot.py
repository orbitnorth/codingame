#!/usr/bin/env python3
"""ODC Champions 2026 Qualifications bot v4 — Zero over-defense, attrition-cascade eval & multi-turn rollout."""

import sys
import time


def read_ints() -> list[int]:
    return list(map(int, sys.stdin.readline().split()))


def eval_board(
    n: int,
    adj: list[list[int]],
    my_u: list[int],
    my_t: list[int],
    opp_u: list[int],
    opp_t: list[int],
    turns_left: int,
) -> float:
    my_ctrl = 0
    opp_ctrl = 0
    ctrls = [0] * n
    for p in range(n):
        if my_u[p] > opp_u[p]:
            ctrls[p] = 1
            my_ctrl += 1
        elif opp_u[p] > my_u[p]:
            ctrls[p] = -1
            opp_ctrl += 1

    if my_ctrl == n:
        return 1e9
    if sum(my_u) == 0:
        return -1e9

    ctrl_w = 240.0 if turns_left <= 4 else 120.0
    unit_w = 1.0 if turns_left <= 2 else 9.0
    score = (my_ctrl - opp_ctrl) * ctrl_w + (sum(my_u) - sum(opp_u)) * unit_w

    for p in range(n):
        deg = len(adj[p])
        my_nbrs = sum(1 for nb in adj[p] if ctrls[nb] == 1)
        opp_nbrs = sum(1 for nb in adj[p] if ctrls[nb] == -1)

        if ctrls[p] == 1:
            if opp_nbrs > my_nbrs:
                score -= 38.0 if my_u[p] == 1 else 16.0
            elif my_nbrs > opp_nbrs:
                score += 14.0
            else:
                score += 5.0
            # Penalize dead/excess units sitting on safe interior planets
            excess = my_u[p] - opp_u[p] - 1
            if excess > 2 and opp_nbrs == 0 and (deg < 6 or turns_left <= 2):
                score -= excess * 2.5
        elif ctrls[p] == -1:
            if my_nbrs > opp_nbrs:
                score += 32.0 if opp_u[p] == 1 else 14.0
        else:
            if my_nbrs > opp_nbrs:
                score += 5.0

        # High-degree spread hub potential (deg >= 6 generates net free units!)
        if turns_left > 2 and deg >= 6:
            hub_val = (deg - 5) * 18.0
            if my_u[p] >= 5:
                score += hub_val
            elif my_u[p] > 0:
                score += hub_val * (my_u[p] / 5.0) * 0.7

        if turns_left > 2:
            if my_t[p] == 0 and ctrls[p] != 1:
                score -= 6.0
            else:
                score += min(my_t[p], 4) * 2.0

    return score


def pick_best_spread(
    n: int,
    adj: list[list[int]],
    my_u: list[int],
    opp_u: list[int],
    assigns: list[int],
    turns_left: int,
) -> int | None:
    counts: dict[int, int] = {}
    for p in assigns:
        counts[p] = counts.get(p, 0) + 1
    best_sp = None
    best_val = 0.0
    for p in range(n):
        u_after = my_u[p] + counts.get(p, 0)
        if u_after < 5:
            continue
        deg = len(adj[p])
        net_units = deg - 5
        # Flips on neighbors + keeping p if possible
        flips = sum(1 for nb in adj[p] if my_u[nb] == opp_u[nb] or my_u[nb] == opp_u[nb] - 1)
        lose_p = 1.0 if (my_u[p] > opp_u[p] and u_after - 5 <= opp_u[p]) else 0.0
        val = net_units * (2.5 if turns_left > 2 else 0.5) + flips * 2.0 - lose_p * 3.5
        if val > best_val:
            best_val = val
            best_sp = p
    return best_sp


def estimate_opp_move(
    n: int,
    adj: list[list[int]],
    my_u: list[int],
    opp_u: list[int],
    opp_t: list[int],
) -> tuple[list[int], int | None]:
    opp_valid = [
        p for p in range(n)
        if opp_t[p] > 0 and (opp_u[p] > 0 or any(opp_u[nb] > my_u[nb] for nb in adj[p]))
    ]
    if not opp_valid:
        opp_sp = max((p for p in range(n) if opp_u[p] >= 5), key=lambda p: len(adj[p]), default=None)
        return [], opp_sp

    def opp_score(p: int) -> float:
        diff = opp_u[p] - my_u[p]
        if diff >= 2 and len(adj[p]) < 6:
            return -50.0
        s = len(adj[p]) * 3.0
        if -3 <= diff <= 1:
            s += 30.0 / (abs(diff) + 1)
        return s

    ranked = sorted(opp_valid, key=opp_score, reverse=True)
    if len(ranked) >= 2:
        assigns = [ranked[0], ranked[0], ranked[0], ranked[1], ranked[1]]
    else:
        assigns = [ranked[0]] * 5

    opp_sp = None
    best_sp_val = 0
    for p in range(n):
        extra = assigns.count(p)
        if opp_u[p] + extra >= 5 and opp_u[p] + extra - 5 >= my_u[p]:
            val = len(adj[p]) - 4
            if val > best_sp_val:
                best_sp_val = val
                opp_sp = p
    return assigns, opp_sp


def step_state(
    n: int,
    adj: list[list[int]],
    my_u: list[int],
    my_t: list[int],
    opp_u: list[int],
    opp_t: list[int],
    assigns: list[int],
    spread_p: int | None,
    opp_assigns: list[int],
    opp_spread: int | None,
) -> tuple[list[int], list[int], list[int], list[int]]:
    mu = my_u[:]
    mt = my_t[:]
    ou = opp_u[:]
    ot = opp_t[:]

    my_valid = [
        mt[p] > 0 and (mu[p] > 0 or any(mu[nb] > ou[nb] for nb in adj[p]))
        for p in range(n)
    ]
    my_touched = set()
    for p in assigns:
        if my_valid[p]:
            mu[p] += 1
            my_touched.add(p)
    for p in my_touched:
        mt[p] = max(0, mt[p] - 1)

    opp_touched = set()
    for p in opp_assigns:
        ou[p] += 1
        opp_touched.add(p)
    for p in opp_touched:
        ot[p] = max(0, ot[p] - 1)

    do_my_sp = spread_p is not None and mu[spread_p] >= 5
    do_opp_sp = opp_spread is not None and ou[opp_spread] >= 5
    if do_my_sp:
        mu[spread_p] -= 5
        for nb in adj[spread_p]:
            mu[nb] += 1
    if do_opp_sp:
        ou[opp_spread] -= 5
        for nb in adj[opp_spread]:
            ou[nb] += 1

    ctrls = [1 if mu[p] > ou[p] else (-1 if ou[p] > mu[p] else 0) for p in range(n)]
    m_loss = [0] * n
    o_loss = [0] * n
    for p in range(n):
        mn = sum(1 for nb in adj[p] if ctrls[nb] == 1)
        on = sum(1 for nb in adj[p] if ctrls[nb] == -1)
        if on > mn and mu[p] > 0:
            m_loss[p] = 1
        if mn > on and ou[p] > 0:
            o_loss[p] = 1
    for p in range(n):
        mu[p] -= m_loss[p]
        ou[p] -= o_loss[p]

    return mu, mt, ou, ot


def generate_plans(
    n: int,
    adj: list[list[int]],
    my_u: list[int],
    my_t: list[int],
    opp_u: list[int],
    turns_left: int,
) -> list[list[int]]:
    valid = [
        p for p in range(n)
        if my_t[p] > 0 and (my_u[p] > 0 or any(my_u[nb] > opp_u[nb] for nb in adj[p]))
    ]
    if not valid:
        return [[0, 0, 0, 0, 0]]

    ctrls = [1 if my_u[p] > opp_u[p] else (-1 if opp_u[p] > my_u[p] else 0) for p in range(n)]

    def planet_priority(p: int) -> float:
        deg = len(adj[p])
        diff = my_u[p] - opp_u[p]
        mn = sum(1 for nb in adj[p] if ctrls[nb] == 1)
        on = sum(1 for nb in adj[p] if ctrls[nb] == -1)

        # Never waste units on already-safe planets unless building a deg >= 6 spread hub
        if diff >= 3 or (diff == 2 and on <= mn):
            if not (deg >= 6 and my_u[p] < 5 and turns_left > 3):
                return -100.0 + deg

        leverage = sum(
            1 for nb in adj[p]
            if abs(sum(1 for x in adj[nb] if ctrls[x] == 1) - sum(1 for x in adj[nb] if ctrls[x] == -1)) <= 1
        )
        s = deg * 3.5 + leverage * 6.0
        if diff == 0:
            s += 42.0
        elif -4 <= diff < 0:
            s += 38.0 / (-diff + 1)
        elif diff == 1 and on >= mn:
            s += 34.0
        if deg >= 6 and my_u[p] < 5 and turns_left > 3:
            s += (deg - 5) * 9.0
        s += min(my_t[p], 4) * 1.5
        return s

    ranked = sorted(valid, key=planet_priority, reverse=True)
    top_k = ranked[: min(7, len(ranked))]

    cand_assigns: list[list[int]] = []
    for i in range(min(4, len(top_k))):
        p = top_k[i]
        cand_assigns.append([p] * 5)
        for j in range(min(4, len(top_k))):
            if i == j:
                continue
            q = top_k[j]
            cand_assigns.append([p, p, p, q, q])
            cand_assigns.append([p, p, p, p, q])

    if len(top_k) >= 3:
        p0, p1, p2 = top_k[0], top_k[1], top_k[2]
        cand_assigns.append([p0, p0, p1, p1, p2])
        cand_assigns.append([p0, p0, p2, p2, p1])

    if turns_left <= 2:
        cand_assigns.append([ranked[i % len(ranked)] for i in range(5)])

    unique_plans: list[list[int]] = []
    seen = set()
    for pl in cand_assigns:
        key = tuple(sorted(pl))
        if key not in seen:
            seen.add(key)
            unique_plans.append(pl)
    return unique_plans


def choose_move(
    n: int,
    adj: list[list[int]],
    my_u: list[int],
    my_t: list[int],
    opp_u: list[int],
    opp_t: list[int],
    turns_left: int,
    deadline: float,
) -> tuple[list[int], int | None]:
    plans = generate_plans(n, adj, my_u, my_t, opp_u, turns_left)
    opp_assigns, opp_spread = estimate_opp_move(n, adj, my_u, opp_u, opp_t)

    scored_1ply = []
    for plan in plans:
        if time.perf_counter() > deadline:
            break
        counts: dict[int, int] = {}
        for p in plan:
            counts[p] = counts.get(p, 0) + 1

        spread_cands: list[int | None] = [None]
        sp_list = [
            p for p in range(n)
            if my_u[p] + counts.get(p, 0) >= 5
            and not (my_u[p] >= 5 and counts.get(p, 0) >= 3)  # avoid assign-and-drain waste
        ]
        sp_list.sort(key=lambda p: len(adj[p]), reverse=True)
        spread_cands.extend(sp_list[:3])

        for sp in spread_cands:
            if time.perf_counter() > deadline:
                break
            mu2, mt2, ou2, ot2 = step_state(
                n, adj, my_u, my_t, opp_u, opp_t, plan, sp, opp_assigns, opp_spread
            )
            sc = eval_board(n, adj, mu2, mt2, ou2, ot2, turns_left - 1)
            scored_1ply.append((sc, plan, sp, (mu2, mt2, ou2, ot2)))

    if not scored_1ply:
        return plans[0], None

    scored_1ply.sort(key=lambda x: x[0], reverse=True)

    # 2-turn rollout on top 6 candidates
    if turns_left <= 1 or time.perf_counter() > deadline - 0.008:
        return scored_1ply[0][1], scored_1ply[0][2]

    best_roll = -1e18
    best_plan = scored_1ply[0][1]
    best_spread = scored_1ply[0][2]

    for sc1, plan1, sp1, (mu2, mt2, ou2, ot2) in scored_1ply[:6]:
        if time.perf_counter() > deadline:
            break
        cur_mu, cur_mt, cur_ou, cur_ot = mu2, mt2, ou2, ot2
        roll_sc = sc1
        for d in range(1, min(3, turns_left)):
            if time.perf_counter() > deadline:
                break
            p_next = generate_plans(n, adj, cur_mu, cur_mt, cur_ou, turns_left - d)[0]
            sp_next = pick_best_spread(n, adj, cur_mu, cur_ou, p_next, turns_left - d)
            oa, os = estimate_opp_move(n, adj, cur_mu, cur_ou, cur_ot)
            cur_mu, cur_mt, cur_ou, cur_ot = step_state(
                n, adj, cur_mu, cur_mt, cur_ou, cur_ot, p_next, sp_next, oa, os
            )
            roll_sc = eval_board(n, adj, cur_mu, cur_mt, cur_ou, cur_ot, turns_left - d - 1)
        if roll_sc > best_roll:
            best_roll = roll_sc
            best_plan = plan1
            best_spread = sp1

    return best_plan, best_spread


def main() -> None:
    n, m = read_ints()
    adj: list[list[int]] = [[] for _ in range(n)]
    for _ in range(m):
        u, v = read_ints()
        adj[u].append(v)
        adj[v].append(u)

    turn = 0
    while True:
        first = sys.stdin.readline()
        if not first:
            break
        start = time.perf_counter()
        deadline = start + (0.85 if turn == 0 else 0.036)

        my_u = [0] * n
        my_t = [0] * n
        opp_u = [0] * n
        opp_t = [0] * n

        for i in range(n):
            line = first if i == 0 else sys.stdin.readline()
            mu, mt, ou, ot, _ca = map(int, line.split())
            my_u[i] = mu
            my_t[i] = mt
            opp_u[i] = ou
            opp_t[i] = ot

        plan, spread_p = choose_move(
            n, adj, my_u, my_t, opp_u, opp_t, n - turn, deadline
        )
        for p in plan:
            print(p)
        print("NONE" if spread_p is None else spread_p, flush=True)
        turn += 1


if __name__ == "__main__":
    main()
