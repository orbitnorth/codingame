#!/usr/bin/env python3
"""Copy-pasteable, stdlib-only advanced CodinGame search & optimization algorithms (Python 3.10+).

Included building blocks:
- rhea_search: Rolling Horizon Evolutionary Algorithm (1+1 EA or small-pop GA + shift buffer)
- mcts_uct: MCTS with UCT, optional Progressive Widening (PW) & 2-player max/min turns
- regret_matching: Zero-sum matrix Nash equilibrium solver via Regret Matching
- duct_search: Simultaneous-turn Decoupled UCT (DUCT)
- late_acceptance_hill_climbing: Anytime LAHC (zero temperature tuning)
- tabu_search: Short-term memory Tabu Search with aspiration criterion
- large_neighborhood_search: Anytime LNS (Ruin-and-Recreate)
- chokudai_search: Anytime multi-depth cyclic Beam Search
- spsa_optimize: Offline 2-eval-per-step SPSA hyperparameter tuner

Run `python -B advanced_algorithms.py` to execute deterministic self-tests.
"""

from __future__ import annotations

import heapq
import inspect
import math
import random
import time
from typing import Any, Callable, Iterable, Sequence


def _is_expired(deadline: Any) -> bool:
    if hasattr(deadline, "expired"):
        return bool(deadline.expired())
    return time.perf_counter() >= float(deadline)


def _make_rng(seed: int | None = None, rng: random.Random | None = None) -> random.Random:
    if rng is not None:
        return rng
    if seed is not None:
        return random.Random(seed)
    return random.Random()


def _accepts_rng_arg(fn: Callable[..., Any]) -> bool:
    try:
        params = list(inspect.signature(fn).parameters.values())
    except (TypeError, ValueError):
        return False
    positional = [
        p
        for p in params
        if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    ]
    has_varargs = any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in params)
    return len(positional) >= 2 or has_varargs


def rhea_search(
    init_horizon: list[Any],
    eval_seq_fn: Callable[[list[Any]], float],
    mutate_fn: Callable[..., list[Any]],
    deadline: Any,
    pop_size: int = 1,
    shift_prev: list[Any] | None = None,
    seed: int | None = None,
    rng: random.Random | None = None,
) -> tuple[list[Any], float]:
    """Rolling Horizon Evolutionary Algorithm maximizing `eval_seq_fn(seq)`."""
    rng_obj = _make_rng(seed, rng)
    pass_rng = _accepts_rng_arg(mutate_fn)

    def _mutate(seq: list[Any]) -> list[Any]:
        return mutate_fn(seq, rng_obj) if pass_rng else mutate_fn(seq)

    best_seq = list(init_horizon)
    best_score = float(eval_seq_fn(best_seq))

    if shift_prev is not None and len(shift_prev) > 0:
        shifted = list(shift_prev[1:])
        target_len = len(init_horizon)
        if target_len > 0:
            while len(shifted) < target_len:
                shifted.append(init_horizon[len(shifted)])
            if len(shifted) > target_len:
                shifted = shifted[:target_len]
        shifted_score = float(eval_seq_fn(shifted))
        if shifted_score > best_score:
            best_seq = shifted
            best_score = shifted_score

    if _is_expired(deadline):
        return best_seq, best_score

    if pop_size <= 1:
        curr_seq = list(best_seq)
        curr_score = best_score
        iters = 0
        while not ((iters & 31) == 0 and _is_expired(deadline)):
            cand = _mutate(list(curr_seq))
            cand_score = float(eval_seq_fn(cand))
            if cand_score >= curr_score:
                curr_seq = cand
                curr_score = cand_score
                if curr_score > best_score:
                    best_seq = list(curr_seq)
                    best_score = curr_score
            iters += 1
        return best_seq, best_score

    pop: list[tuple[float, list[Any]]] = [(best_score, list(best_seq))]
    for _ in range(pop_size - 1):
        if _is_expired(deadline):
            break
        cand = _mutate(list(best_seq))
        sc = float(eval_seq_fn(cand))
        pop.append((sc, cand))
        if sc > best_score:
            best_seq = list(cand)
            best_score = sc

    pop.sort(key=lambda item: item[0], reverse=True)
    iters = 0
    while not ((iters & 15) == 0 and _is_expired(deadline)):
        elite_count = max(1, len(pop) // 2)
        next_pop: list[tuple[float, list[Any]]] = [pop[0]]
        for idx in range(1, len(pop)):
            if (iters & 15) == 0 and _is_expired(deadline):
                break
            parent = pop[rng_obj.randrange(elite_count)][1]
            child = _mutate(list(parent))
            sc = float(eval_seq_fn(child))
            next_pop.append((sc, child))
            if sc > best_score:
                best_seq = list(child)
                best_score = sc
            iters += 1
        next_pop.sort(key=lambda item: item[0], reverse=True)
        pop = next_pop[:pop_size]
        iters += 1

    return best_seq, best_score


class _MctsNode:
    __slots__ = (
        "state",
        "player",
        "step_reward",
        "done",
        "actions",
        "children",
        "visits",
        "value_sum",
    )

    def __init__(
        self,
        state: Any,
        player: int,
        step_reward: float,
        done: bool,
        actions: list[Any],
    ) -> None:
        self.state = state
        self.player = player
        self.step_reward = step_reward
        self.done = done
        self.actions = actions
        self.children: list[tuple[Any, _MctsNode]] = []
        self.visits = 0
        self.value_sum = 0.0


def mcts_uct(
    root_state: Any,
    legal_actions_fn: Callable[[Any], Sequence[Any]],
    step_fn: Callable[[Any, Any], tuple[Any, float, bool]],
    rollout_fn: Callable[..., float],
    deadline: Any,
    c_uct: float = 1.414,
    pw_c: float = 0.0,
    pw_alpha: float = 0.5,
    prior_fn: Callable[[Any, Any], float] | None = None,
    turn_fn: Callable[[Any], int] | None = None,
    seed: int | None = None,
    rng: random.Random | None = None,
) -> tuple[Any, dict[Any, int]]:
    """MCTS with UCT, optional Progressive Widening, and optional 2-player max/min turns."""
    rng_obj = _make_rng(seed, rng)
    pass_rng = _accepts_rng_arg(rollout_fn)

    def _rollout(st: Any) -> float:
        return float(rollout_fn(st, rng_obj) if pass_rng else rollout_fn(st))

    def _ordered_actions(st: Any) -> list[Any]:
        acts = list(legal_actions_fn(st))
        if pw_c > 0.0 and prior_fn is not None and len(acts) > 1:
            acts.sort(key=lambda a: float(prior_fn(st, a)), reverse=True)
        return acts

    root_actions = _ordered_actions(root_state)
    if not root_actions:
        return None, {}

    root_player = turn_fn(root_state) if turn_fn is not None else 0
    root = _MctsNode(root_state, root_player, 0.0, False, root_actions)

    if _is_expired(deadline):
        return root_actions[0], {a: 0 for a in root_actions}

    iters = 0
    while not ((iters & 31) == 0 and _is_expired(deadline)):
        node = root
        path: list[_MctsNode] = [node]
        cum_reward = 0.0

        while not node.done and node.actions:
            if pw_c > 0.0:
                cap = min(
                    len(node.actions),
                    max(1, int(pw_c * (max(1, node.visits) ** pw_alpha))),
                )
            else:
                cap = len(node.actions)

            if len(node.children) < cap:
                act = node.actions[len(node.children)]
                next_state, step_r, done = step_fn(node.state, act)
                cum_reward += float(step_r)
                next_actions = [] if done else _ordered_actions(next_state)
                next_player = turn_fn(next_state) if turn_fn is not None else 0
                child = _MctsNode(next_state, next_player, float(step_r), bool(done), next_actions)
                node.children.append((act, child))
                path.append(child)
                node = child
                break

            log_n = math.log(max(1, node.visits))
            best_child: _MctsNode | None = None
            best_uct = -math.inf
            sign = -1.0 if node.player == 1 else 1.0
            for _act, ch in node.children:
                if ch.visits == 0:
                    uct = math.inf
                else:
                    mean_v = sign * (ch.value_sum / ch.visits)
                    uct = mean_v + c_uct * math.sqrt(log_n / ch.visits)
                if uct > best_uct:
                    best_uct = uct
                    best_child = ch

            assert best_child is not None
            cum_reward += best_child.step_reward
            node = best_child
            path.append(node)

        val = cum_reward + _rollout(node.state)
        for p_node in path:
            p_node.visits += 1
            p_node.value_sum += val

        iters += 1

    visits_map: dict[Any, int] = {a: 0 for a in root.actions}
    best_action = root.actions[0]
    best_visits = -1
    best_mean = -math.inf
    sign = -1.0 if root.player == 1 else 1.0

    for act, ch in root.children:
        visits_map[act] = ch.visits
        mean_v = sign * (ch.value_sum / ch.visits) if ch.visits > 0 else -math.inf
        if ch.visits > best_visits or (ch.visits == best_visits and mean_v > best_mean):
            best_visits = ch.visits
            best_mean = mean_v
            best_action = act

    return best_action, visits_map


def regret_matching(
    payoff_matrix: Sequence[Sequence[float]],
    iterations: int = 200,
) -> tuple[list[float], list[float]]:
    """Compute time-averaged Nash strategies for a zero-sum M x N matrix."""
    m = len(payoff_matrix)
    if m == 0:
        return [], []
    n = len(payoff_matrix[0])
    if n == 0:
        return [], []

    if iterations <= 0:
        return [1.0 / m] * m, [1.0 / n] * n

    row_regret = [0.0] * m
    col_regret = [0.0] * n
    row_sum = [0.0] * m
    col_sum = [0.0] * n

    def _normalize_pos(regrets: list[float]) -> list[float]:
        pos = [r if r > 0.0 else 0.0 for r in regrets]
        total = sum(pos)
        if total > 0.0:
            inv = 1.0 / total
            return [x * inv for x in pos]
        inv = 1.0 / len(regrets)
        return [inv] * len(regrets)

    for _ in range(iterations):
        p = _normalize_pos(row_regret)
        q = _normalize_pos(col_regret)
        for i in range(m):
            row_sum[i] += p[i]
        for j in range(n):
            col_sum[j] += q[j]

        row_u = [0.0] * m
        ev = 0.0
        for i in range(m):
            row_i = payoff_matrix[i]
            u_i = 0.0
            for j in range(n):
                u_i += row_i[j] * q[j]
            row_u[i] = u_i
            ev += p[i] * u_i

        for i in range(m):
            row_regret[i] += row_u[i] - ev

        for j in range(n):
            row_pay_j = 0.0
            for i in range(m):
                row_pay_j += p[i] * payoff_matrix[i][j]
            col_regret[j] += ev - row_pay_j

    inv_it = 1.0 / iterations
    return [x * inv_it for x in row_sum], [x * inv_it for x in col_sum]


class _DuctNode:
    __slots__ = (
        "state",
        "cum_reward",
        "done",
        "my_actions",
        "opp_actions",
        "my_visits",
        "my_val",
        "opp_visits",
        "opp_val",
        "children",
        "visits",
    )

    def __init__(
        self,
        state: Any,
        cum_reward: float,
        done: bool,
        my_actions: list[Any],
        opp_actions: list[Any],
    ) -> None:
        self.state = state
        self.cum_reward = cum_reward
        self.done = done
        self.my_actions = my_actions
        self.opp_actions = opp_actions
        self.my_visits = [0] * len(my_actions)
        self.my_val = [0.0] * len(my_actions)
        self.opp_visits = [0] * len(opp_actions)
        self.opp_val = [0.0] * len(opp_actions)
        self.children: dict[tuple[int, int], _DuctNode] = {}
        self.visits = 0


def duct_search(
    root_state: Any,
    my_actions_fn: Callable[[Any], Sequence[Any]],
    opp_actions_fn: Callable[[Any], Sequence[Any]],
    step_fn: Callable[[Any, Any, Any], tuple[Any, float, bool]],
    rollout_fn: Callable[..., float],
    deadline: Any,
    c_uct: float = 1.414,
    seed: int | None = None,
    rng: random.Random | None = None,
) -> tuple[Any, dict[Any, int]]:
    """Simultaneous-turn Decoupled UCT returning (best_my_action, my_action_visits)."""
    rng_obj = _make_rng(seed, rng)
    pass_rng = _accepts_rng_arg(rollout_fn)

    def _rollout(st: Any) -> float:
        return float(rollout_fn(st, rng_obj) if pass_rng else rollout_fn(st))

    my_root_acts = list(my_actions_fn(root_state))
    if not my_root_acts:
        return None, {}
    opp_root_acts = list(opp_actions_fn(root_state))
    if not opp_root_acts:
        return my_root_acts[0], {a: 0 for a in my_root_acts}

    root = _DuctNode(root_state, 0.0, False, my_root_acts, opp_root_acts)
    if _is_expired(deadline):
        return my_root_acts[0], {a: 0 for a in my_root_acts}

    def _select_arm(visits_arr: list[int], val_arr: list[float], total_n: int) -> int:
        unvisited = [idx for idx, v in enumerate(visits_arr) if v == 0]
        if unvisited:
            return unvisited[rng_obj.randrange(len(unvisited))]
        log_n = math.log(max(1, total_n))
        best_i = 0
        best_u = -math.inf
        for idx, v in enumerate(visits_arr):
            u = (val_arr[idx] / v) + c_uct * math.sqrt(log_n / v)
            if u > best_u:
                best_u = u
                best_i = idx
        return best_i

    iters = 0
    while not ((iters & 31) == 0 and _is_expired(deadline)):
        node = root
        trace: list[tuple[_DuctNode, int, int]] = []

        while not node.done and node.my_actions and node.opp_actions:
            mi = _select_arm(node.my_visits, node.my_val, node.visits)
            oj = _select_arm(node.opp_visits, node.opp_val, node.visits)
            trace.append((node, mi, oj))

            key = (mi, oj)
            child = node.children.get(key)
            if child is None:
                ns, r01, done = step_fn(node.state, node.my_actions[mi], node.opp_actions[oj])
                if done:
                    c_my: list[Any] = []
                    c_opp: list[Any] = []
                else:
                    c_my = list(my_actions_fn(ns))
                    c_opp = list(opp_actions_fn(ns))
                child = _DuctNode(ns, node.cum_reward + float(r01), bool(done), c_my, c_opp)
                node.children[key] = child
                node = child
                break
            node = child

        if node.done and node.cum_reward != 0.0:
            val = node.cum_reward
        else:
            val = node.cum_reward + _rollout(node.state)

        opp_val = 1.0 - val
        for p_node, mi, oj in trace:
            p_node.visits += 1
            p_node.my_visits[mi] += 1
            p_node.my_val[mi] += val
            p_node.opp_visits[oj] += 1
            p_node.opp_val[oj] += opp_val

        iters += 1

    visits_map = {act: root.my_visits[i] for i, act in enumerate(root.my_actions)}
    best_idx = 0
    best_v = -1
    best_mean = -math.inf
    for i in range(len(root.my_actions)):
        v = root.my_visits[i]
        m = (root.my_val[i] / v) if v > 0 else -math.inf
        if v > best_v or (v == best_v and m > best_mean):
            best_v = v
            best_mean = m
            best_idx = i

    return root.my_actions[best_idx], visits_map


def late_acceptance_hill_climbing(
    init_sol: Any,
    score_fn: Callable[[Any], float],
    mutate_fn: Callable[..., Any],
    deadline: Any,
    history_len: int = 50,
    maximize: bool = True,
    seed: int | None = None,
    rng: random.Random | None = None,
) -> tuple[Any, float]:
    """Anytime Late Acceptance Hill Climbing (LAHC)."""
    rng_obj = _make_rng(seed, rng)
    pass_rng = _accepts_rng_arg(mutate_fn)

    curr = init_sol
    curr_score = float(score_fn(curr))
    best = curr
    best_score = curr_score

    hist_size = max(1, int(history_len))
    history = [curr_score] * hist_size

    iters = 0
    while not ((iters & 63) == 0 and _is_expired(deadline)):
        cand = mutate_fn(curr, rng_obj) if pass_rng else mutate_fn(curr)
        cand_score = float(score_fn(cand))
        v = iters % hist_size

        if maximize:
            accept = cand_score >= curr_score or cand_score >= history[v]
            strictly_better = cand_score > best_score
        else:
            accept = cand_score <= curr_score or cand_score <= history[v]
            strictly_better = cand_score < best_score

        if accept:
            curr = cand
            curr_score = cand_score
            if strictly_better:
                best = curr
                best_score = curr_score

        history[v] = curr_score
        iters += 1

    return best, best_score


def tabu_search(
    init_sol: Any,
    score_fn: Callable[[Any], float],
    neighbors_fn: Callable[[Any], Iterable[tuple[Any, Any]]],
    deadline: Any,
    tenure: int = 7,
    maximize: bool = True,
) -> tuple[Any, float]:
    """Anytime Tabu Search with short-term move tenure and aspiration criterion."""
    curr = init_sol
    curr_score = float(score_fn(curr))
    best = curr
    best_score = curr_score

    tabu_until: dict[Any, int] = {}
    safe_tenure = max(1, int(tenure))
    iters = 0

    while not _is_expired(deadline):
        best_admissible_key: Any = None
        best_admissible_sol: Any = None
        best_admissible_score = -math.inf if maximize else math.inf
        found_admissible = False

        best_any_key: Any = None
        best_any_sol: Any = None
        best_any_score = -math.inf if maximize else math.inf
        found_any = False

        inner = 0
        for move_key, cand in neighbors_fn(curr):
            if (inner & 63) == 0 and _is_expired(deadline):
                break
            inner += 1
            sc = float(score_fn(cand))

            if not found_any or (sc > best_any_score if maximize else sc < best_any_score):
                best_any_key = move_key
                best_any_sol = cand
                best_any_score = sc
                found_any = True

            is_tabu = tabu_until.get(move_key, -1) > iters
            aspiration = (sc > best_score) if maximize else (sc < best_score)
            if (not is_tabu) or aspiration:
                if not found_admissible or (
                    sc > best_admissible_score if maximize else sc < best_admissible_score
                ):
                    best_admissible_key = move_key
                    best_admissible_sol = cand
                    best_admissible_score = sc
                    found_admissible = True

        if not found_any:
            break

        if found_admissible:
            chosen_key = best_admissible_key
            curr = best_admissible_sol
            curr_score = best_admissible_score
        else:
            chosen_key = best_any_key
            curr = best_any_sol
            curr_score = best_any_score

        tabu_until[chosen_key] = iters + safe_tenure
        if (curr_score > best_score) if maximize else (curr_score < best_score):
            best = curr
            best_score = curr_score

        iters += 1
        if (iters & 255) == 0:
            tabu_until = {k: exp for k, exp in tabu_until.items() if exp > iters}

    return best, best_score


def large_neighborhood_search(
    init_sol: Any,
    score_fn: Callable[[Any], float],
    ruin_fn: Callable[..., Any],
    repair_fn: Callable[..., Any],
    deadline: Any,
    maximize: bool = True,
    accept_worse_prob: float = 0.0,
    seed: int | None = None,
    rng: random.Random | None = None,
) -> tuple[Any, float]:
    """Anytime Large Neighborhood Search (Ruin-and-Recreate)."""
    rng_obj = _make_rng(seed, rng)
    ruin_rng = _accepts_rng_arg(ruin_fn)
    repair_rng = _accepts_rng_arg(repair_fn)

    curr = init_sol
    curr_score = float(score_fn(curr))
    best = curr
    best_score = curr_score

    iters = 0
    while not ((iters & 15) == 0 and _is_expired(deadline)):
        partial = ruin_fn(curr, rng_obj) if ruin_rng else ruin_fn(curr)
        cand = repair_fn(partial, rng_obj) if repair_rng else repair_fn(partial)
        cand_score = float(score_fn(cand))

        improved = (cand_score >= curr_score) if maximize else (cand_score <= curr_score)
        if improved or (accept_worse_prob > 0.0 and rng_obj.random() < accept_worse_prob):
            curr = cand
            curr_score = cand_score
            if (curr_score > best_score) if maximize else (curr_score < best_score):
                best = curr
                best_score = curr_score

        iters += 1

    return best, best_score


def chokudai_search(
    root: Any,
    expand_fn: Callable[[Any], Iterable[tuple[Any, Any]]],
    eval_fn: Callable[[Any], float],
    max_depth: int,
    deadline: Any,
    beam_width: int = 4,
    state_key: Callable[[Any], Any] | None = None,
) -> list[Any]:
    """Anytime Chokudai Search maintaining one priority queue per depth."""
    if max_depth <= 0 or beam_width <= 0:
        return []

    queues: list[list[tuple[float, int, Any, list[Any]]]] = [[] for _ in range(max_depth + 1)]
    seen_best: list[dict[Any, float]] = [{} for _ in range(max_depth + 1)]
    uid = 0

    root_score = float(eval_fn(root))
    heapq.heappush(queues[0], (-root_score, uid, root, []))
    uid += 1

    best_nonempty_depth = 0
    best_path: list[Any] = []
    best_path_score = -math.inf

    iters = 0
    while not _is_expired(deadline):
        progressed = False
        for d in range(max_depth):
            q = queues[d]
            if not q:
                continue
            popped = 0
            while q and popped < beam_width:
                if (iters & 31) == 0 and _is_expired(deadline):
                    break
                _neg_sc, _id, state, path = heapq.heappop(q)
                popped += 1
                for action, next_state in expand_fn(state):
                    if (iters & 31) == 0 and _is_expired(deadline):
                        break
                    iters += 1

                    ns_score = float(eval_fn(next_state))
                    if state_key is not None:
                        k = state_key(next_state)
                        prev = seen_best[d + 1].get(k)
                        if prev is not None and ns_score <= prev:
                            continue
                        seen_best[d + 1][k] = ns_score

                    new_path = path + [action]
                    heapq.heappush(queues[d + 1], (-ns_score, uid, next_state, new_path))
                    uid += 1
                    progressed = True

                    if (d + 1) > best_nonempty_depth or (
                        (d + 1) == best_nonempty_depth and ns_score > best_path_score
                    ):
                        best_nonempty_depth = d + 1
                        best_path = new_path
                        best_path_score = ns_score

                if (iters & 31) == 0 and _is_expired(deadline):
                    break

            if (iters & 31) == 0 and _is_expired(deadline):
                break

        if not progressed:
            break

    if queues[max_depth]:
        return queues[max_depth][0][3]
    return best_path


def spsa_optimize(
    init_params: Sequence[float],
    eval_fn: Callable[[list[float]], float],
    iterations: int,
    bounds: Sequence[tuple[float, float]] | None = None,
    a: float = 0.2,
    c: float = 0.1,
    alpha: float = 0.602,
    gamma: float = 0.101,
    A: float = 10.0,
    seed: int | None = None,
    rng: random.Random | None = None,
) -> tuple[list[float], float]:
    """Offline SPSA optimizer maximizing `eval_fn(params)` using 2 evals/step."""
    rng_obj = _make_rng(seed, rng)
    theta = [float(x) for x in init_params]
    d = len(theta)

    def _clamp(vec: list[float]) -> list[float]:
        if bounds is None:
            return vec
        out = vec[:]
        for i, (lo, hi) in enumerate(bounds):
            if out[i] < lo:
                out[i] = float(lo)
            elif out[i] > hi:
                out[i] = float(hi)
        return out

    theta = _clamp(theta)
    best_theta = theta[:]
    best_score = float(eval_fn(best_theta))

    if d == 0 or iterations <= 0:
        return best_theta, best_score

    for k in range(iterations):
        ak = a / ((k + 1.0 + A) ** alpha)
        ck = c / ((k + 1.0) ** gamma)
        delta = [1.0 if rng_obj.random() < 0.5 else -1.0 for _ in range(d)]

        theta_plus = _clamp([theta[i] + ck * delta[i] for i in range(d)])
        theta_minus = _clamp([theta[i] - ck * delta[i] for i in range(d)])

        y_plus = float(eval_fn(theta_plus))
        y_minus = float(eval_fn(theta_minus))

        if y_plus > best_score:
            best_score = y_plus
            best_theta = theta_plus[:]
        if y_minus > best_score:
            best_score = y_minus
            best_theta = theta_minus[:]

        diff = y_plus - y_minus
        for i in range(d):
            grad_i = diff / (2.0 * ck * delta[i])
            theta[i] += ak * grad_i
        theta = _clamp(theta)

    final_score = float(eval_fn(theta))
    if final_score > best_score:
        best_score = final_score
        best_theta = theta[:]

    return best_theta, best_score


def _run_self_tests() -> None:
    # 1. rhea_search (1+1 EA & pop_size > 1 + shift_prev warm start)
    target_seq = [1, 2, 0, 2, 1]

    def rhea_eval(seq: list[int]) -> float:
        return float(sum(1 for a, b in zip(seq, target_seq) if a == b))

    def rhea_mut(seq: list[int], r: random.Random) -> list[int]:
        out = seq[:]
        idx = r.randrange(len(out))
        out[idx] = r.randrange(3)
        return out

    seq1, sc1 = rhea_search(
        [0, 0, 0, 0, 0],
        rhea_eval,
        rhea_mut,
        deadline=time.perf_counter() + 0.05,
        pop_size=1,
        seed=42,
    )
    assert sc1 == 5.0 and seq1 == target_seq

    seq2, sc2 = rhea_search(
        [0, 0, 0, 0, 0],
        rhea_eval,
        rhea_mut,
        deadline=time.perf_counter() + 0.05,
        pop_size=4,
        shift_prev=[9, 1, 2, 0, 2],
        seed=7,
    )
    assert sc2 == 5.0 and seq2 == target_seq

    # 2. mcts_uct (1-player + progressive widening + 2-player max/min)
    # 2-player 1-step game: root picks 0 or 1; if 0 -> opp picks 0 (val 0.2) or 1 (val 0.1);
    # if 1 -> opp picks 0 (val 0.8) or 1 (val 0.6). Minimax optimal for root is 1 (opp picks 0.6).
    def mcts_actions(st: tuple[int, int]) -> list[int]:
        depth, _ = st
        return [] if depth >= 2 else [0, 1]

    def mcts_step(st: tuple[int, int], act: int) -> tuple[tuple[int, int], float, bool]:
        depth, path_code = st
        nxt = (depth + 1, path_code * 2 + act)
        return nxt, 0.0, nxt[0] >= 2

    def mcts_rollout(st: tuple[int, int], r: random.Random) -> float:
        depth, code = st
        while depth < 2:
            code = code * 2 + r.randrange(2)
            depth += 1
        return [0.2, 0.1, 0.8, 0.6][code]

    best_act, visits = mcts_uct(
        (0, 0),
        mcts_actions,
        mcts_step,
        mcts_rollout,
        deadline=time.perf_counter() + 0.05,
        turn_fn=lambda st: st[0] & 1,
        seed=123,
    )
    assert best_act == 1 and visits[1] > visits[0], f"MCTS failed: {best_act}, {visits}"

    # Progressive Widening test: 10 actions where action 9 has highest prior and score
    pw_act, _pw_vis = mcts_uct(
        0,
        lambda s: list(range(10)) if s == 0 else [],
        lambda _s, a: (a + 1, 0.0, True),
        lambda s: 1.0 if s == 10 else 0.0,
        deadline=time.perf_counter() + 0.03,
        pw_c=1.0,
        pw_alpha=0.5,
        prior_fn=lambda _s, a: float(a),
        seed=99,
    )
    assert pw_act == 9

    # 3. regret_matching (Rock-Paper-Scissors Nash equilibrium)
    rps = [[0.0, -1.0, 1.0], [1.0, 0.0, -1.0], [-1.0, 1.0, 0.0]]
    p_rps, q_rps = regret_matching(rps, iterations=600)
    assert all(abs(x - 1.0 / 3.0) < 0.08 for x in p_rps), f"Unexpected RPS row: {p_rps}"
    assert all(abs(x - 1.0 / 3.0) < 0.08 for x in q_rps), f"Unexpected RPS col: {q_rps}"

    # 4. duct_search (simultaneous game where action 0 dominates action 1)
    # Matrix for root in [0, 1]:
    # opp=0: my=0 -> 0.8, my=1 -> 0.2
    # opp=1: my=0 -> 0.9, my=1 -> 0.3
    duct_act, duct_vis = duct_search(
        0,
        lambda _s: [0, 1],
        lambda _s: [0, 1],
        lambda _s, m, o: (1, [[0.8, 0.9], [0.2, 0.3]][m][o], True),
        lambda _s: 0.0,
        deadline=time.perf_counter() + 0.04,
        seed=11,
    )
    assert duct_act == 0 and duct_vis[0] > duct_vis[1], f"DUCT failed: {duct_act}, {duct_vis}"

    # 5. late_acceptance_hill_climbing (minimization & maximization)
    lahc_sol, lahc_sc = late_acceptance_hill_climbing(
        [0, 0, 0, 0, 0, 0],
        lambda s: float(sum((x - 1) ** 2 for x in s)),
        lambda s, r: [1 - v if i == r.randrange(len(s)) else v for i, v in enumerate(s)],
        deadline=time.perf_counter() + 0.04,
        history_len=15,
        maximize=False,
        seed=5,
    )
    assert lahc_sc == 0.0 and lahc_sol == [1, 1, 1, 1, 1, 1]

    # 6. tabu_search
    def tabu_neighbors(sol: list[int]) -> list[tuple[int, list[int]]]:
        res = []
        for i in range(len(sol)):
            nxt = sol[:]
            nxt[i] = 1 - nxt[i]
            res.append((i, nxt))
        return res

    tabu_sol, tabu_sc = tabu_search(
        [0, 0, 0, 0, 0],
        lambda s: float(sum(s)),
        tabu_neighbors,
        deadline=time.perf_counter() + 0.04,
        tenure=3,
        maximize=True,
    )
    assert tabu_sc == 5.0 and tabu_sol == [1, 1, 1, 1, 1]

    # 7. large_neighborhood_search (ruin 2 bits, repair greedily)
    def lns_ruin(sol: list[int], r: random.Random) -> tuple[list[int], list[int]]:
        idxs = r.sample(range(len(sol)), 2)
        return sol[:], idxs

    def lns_repair(partial: tuple[list[int], list[int]]) -> list[int]:
        sol, idxs = partial
        for idx in idxs:
            sol[idx] = 1
        return sol

    lns_sol, lns_sc = large_neighborhood_search(
        [0, 0, 0, 0, 0, 0],
        lambda s: float(sum(s)),
        lns_ruin,
        lns_repair,
        deadline=time.perf_counter() + 0.04,
        seed=19,
    )
    assert lns_sc == 6.0 and lns_sol == [1, 1, 1, 1, 1, 1]

    # 8. chokudai_search (grid shortest path to (3, 2))
    def grid_expand(pos: tuple[int, int]) -> list[tuple[str, tuple[int, int]]]:
        x, y = pos
        return [("R", (x + 1, y)), ("U", (x, y + 1)), ("L", (x - 1, y)), ("D", (x, y - 1))]

    chok_path = chokudai_search(
        (0, 0),
        grid_expand,
        lambda p: -float(abs(3 - p[0]) + abs(2 - p[1])),
        max_depth=5,
        deadline=time.perf_counter() + 0.05,
        beam_width=2,
        state_key=lambda p: p,
    )
    assert len(chok_path) == 5
    fx, fy = 0, 0
    for step in chok_path:
        if step == "R":
            fx += 1
        elif step == "L":
            fx -= 1
        elif step == "U":
            fy += 1
        elif step == "D":
            fy -= 1
    assert (fx, fy) == (3, 2)

    # 9. spsa_optimize (maximize -(x-2)^2 - (y+1)^2)
    best_p, best_s = spsa_optimize(
        [0.0, 0.0],
        lambda p: -((p[0] - 2.0) ** 2 + (p[1] + 1.0) ** 2),
        iterations=300,
        bounds=[(-5.0, 5.0), (-5.0, 5.0)],
        a=0.5,
        c=0.15,
        seed=42,
    )
    assert best_s > -0.05 and abs(best_p[0] - 2.0) < 0.2 and abs(best_p[1] + 1.0) < 0.2


if __name__ == "__main__":
    _run_self_tests()
    print("advanced_algorithms.py: all self-tests passed.")
