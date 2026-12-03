#pragma once
#ifndef CG_ADVANCED_ALGORITHMS_HPP
#define CG_ADVANCED_ALGORITHMS_HPP

/*
 * ============================================================================
 *  SINGLE-FILE SUBMISSION WARNING (CodinGame C++17)
 * ============================================================================
 *  CodinGame submissions must be a single source file.
 *  NEVER write `#include "cpp_advanced_algorithms.hpp"` in your submission!
 *  Instead, copy-paste ONLY the `namespace cg` structs/functions you need
 *  directly into your single-file `bot.cpp` or `opt.cpp`.
 *
 *  NAMESPACE COLLISION WARNING:
 *  `cpp_bot_template.md` and `cpp_opt_template.md` define a global
 *  `struct DeadlineGuard`. When pasting from this header into those templates,
 *  DO NOT add `using namespace cg;` at file scope—qualify `cg::DeadlineGuard`
 *  (or replace the template's global `DeadlineGuard`).
 * ============================================================================
 */

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <limits>
#include <map>
#include <queue>
#include <tuple>
#include <type_traits>
#include <unordered_map>
#include <utility>
#include <vector>

#ifdef _MSC_VER
#include <intrin.h>
#endif

namespace cg {

// ----------------------------------------------------------------------------
// 1. Fast Deterministic PRNG (XorShift64)
// ----------------------------------------------------------------------------
struct XorShift64 {
    uint64_t state;

    explicit XorShift64(uint64_t seed = 0x9E3779B97F4A7C15ULL)
        : state(seed != 0 ? seed : 0x9E3779B97F4A7C15ULL) {}

    uint64_t next_u64() {
        uint64_t x = state;
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        state = x;
        return x;
    }

    uint64_t next_int(uint64_t bound) {
        return bound > 0 ? (next_u64() % bound) : 0;
    }

    double next_double() {
        return static_cast<double>(next_u64() >> 11) * (1.0 / 9007199254740992.0);
    }
};

// ----------------------------------------------------------------------------
// 2. Portable 64-bit Bitboard Helpers (MSVC / GCC / Clang / SWAR fallback)
// ----------------------------------------------------------------------------
inline int popcount64(uint64_t x) {
#if defined(_MSC_VER) && defined(_M_X64)
    return static_cast<int>(__popcnt64(x));
#elif defined(__GNUC__) || defined(__clang__)
    return __builtin_popcountll(x);
#else
    x -= (x >> 1) & 0x5555555555555555ULL;
    x = (x & 0x3333333333333333ULL) + ((x >> 2) & 0x3333333333333333ULL);
    x = (x + (x >> 4)) & 0x0F0F0F0F0F0F0F0FULL;
    return static_cast<int>((x * 0x0101010101010101ULL) >> 56);
#endif
}

inline int ctz64(uint64_t x) {
    if (x == 0) {
        return 64;
    }
#if defined(_MSC_VER) && (defined(_M_X64) || defined(_M_ARM64))
    unsigned long idx = 0;
    _BitScanForward64(&idx, x);
    return static_cast<int>(idx);
#elif defined(__GNUC__) || defined(__clang__)
    return __builtin_ctzll(x);
#else
    int n = 0;
    if ((x & 0x00000000FFFFFFFFULL) == 0) { n += 32; x >>= 32; }
    if ((x & 0x000000000000FFFFULL) == 0) { n += 16; x >>= 16; }
    if ((x & 0x00000000000000FFULL) == 0) { n += 8;  x >>= 8;  }
    if ((x & 0x000000000000000FULL) == 0) { n += 4;  x >>= 4;  }
    if ((x & 0x0000000000000003ULL) == 0) { n += 2;  x >>= 2;  }
    if ((x & 0x0000000000000001ULL) == 0) { n += 1; }
    return n;
#endif
}

inline int pop_lsb(uint64_t& x) {
    if (x == 0) {
        return -1;
    }
    const int idx = ctz64(x);
    x &= (x - 1);
    return idx;
}

// ----------------------------------------------------------------------------
// 3. Anytime DeadlineGuard
// ----------------------------------------------------------------------------
struct DeadlineGuard {
    using Clock = std::chrono::steady_clock;

    Clock::time_point start;
    Clock::time_point deadline;

    explicit DeadlineGuard(int64_t budget_ms)
        : start(Clock::now()),
          deadline(start + std::chrono::milliseconds(budget_ms)) {}

    bool expired() const {
        return Clock::now() >= deadline;
    }

    bool check(uint64_t iters, uint64_t mask = 63) const {
        return (iters & mask) == 0 && Clock::now() >= deadline;
    }

    double elapsed_ms() const {
        return std::chrono::duration<double, std::milli>(Clock::now() - start).count();
    }
};

// ----------------------------------------------------------------------------
// 4. Zobrist64 Hashing & Transposition Table
// ----------------------------------------------------------------------------
struct Zobrist64 {
    size_t num_cells = 0;
    size_t num_pieces = 0;
    std::vector<uint64_t> table;
    uint64_t side_key = 0;

    Zobrist64() = default;

    Zobrist64(size_t cells, size_t pieces, uint64_t seed = 20261203ULL)
        : num_cells(cells), num_pieces(pieces), table(cells * pieces, 0ULL) {
        XorShift64 rng(seed);
        for (size_t i = 0; i < table.size(); ++i) {
            table[i] = rng.next_u64();
        }
        side_key = rng.next_u64();
    }

    uint64_t key(size_t cell, size_t piece) const {
        return table[cell * num_pieces + piece];
    }

    uint64_t hash_state(const std::vector<std::pair<size_t, size_t>>& cell_pieces,
                        int side = 0) const {
        uint64_t h = (side & 1) ? side_key : 0ULL;
        for (const auto& cp : cell_pieces) {
            h ^= key(cp.first, cp.second);
        }
        return h;
    }

    uint64_t toggle(uint64_t h, size_t cell, size_t piece) const {
        return h ^ key(cell, piece);
    }

    uint64_t toggle_side(uint64_t h) const {
        return h ^ side_key;
    }
};

enum class TTFlag : uint8_t { EXACT, LOWER, UPPER };

struct TTEntry {
    uint64_t key = 0;
    int32_t score = 0;
    int16_t depth = -1;
    TTFlag flag = TTFlag::EXACT;
    int32_t best_move = -1;
};

class TranspositionTable {
public:
    explicit TranspositionTable(size_t min_entries = (1u << 18)) {
        size_t cap = 1;
        while (cap < min_entries) {
            cap <<= 1;
        }
        mask_ = cap - 1;
        entries_.assign(cap, TTEntry{});
    }

    void clear() {
        std::fill(entries_.begin(), entries_.end(), TTEntry{});
    }

    const TTEntry* probe(uint64_t key) const {
        const TTEntry& e = entries_[static_cast<size_t>(key) & mask_];
        if (e.depth >= 0 && e.key == key) {
            return &e;
        }
        return nullptr;
    }

    bool probe(uint64_t key, TTEntry& out) const {
        const TTEntry* e = probe(key);
        if (e == nullptr) {
            return false;
        }
        out = *e;
        return true;
    }

    void store(uint64_t key, int32_t score, int16_t depth, TTFlag flag, int32_t best_move) {
        TTEntry& e = entries_[static_cast<size_t>(key) & mask_];
        if (e.depth < 0 || e.key == key || depth >= e.depth) {
            e.key = key;
            e.score = score;
            e.depth = depth;
            e.flag = flag;
            e.best_move = best_move;
        }
    }

private:
    size_t mask_ = 0;
    std::vector<TTEntry> entries_;
};

// ----------------------------------------------------------------------------
// 5. Iterative Deepening Alpha-Beta Driver
// ----------------------------------------------------------------------------
template <typename Move>
struct AlphaBetaResult {
    Move best_move{};
    int32_t score = 0;
    int completed_depth = 0;
};

template <typename ExplicitMove = void, typename SearchFn>
auto alpha_beta_id(int max_depth,
                   const DeadlineGuard& guard,
                   SearchFn&& search_at_depth) {
    using PairT = std::invoke_result_t<SearchFn&, int, const DeadlineGuard&, bool&>;
    using Move = std::conditional_t<std::is_void_v<ExplicitMove>,
                                    typename PairT::first_type,
                                    ExplicitMove>;

    AlphaBetaResult<Move> res{};
    for (int d = 1; d <= max_depth; ++d) {
        if (d > 1 && guard.expired()) {
            break;
        }
        bool completed_ok = true;
        auto pair_res = search_at_depth(d, guard, completed_ok);
        if (!completed_ok || (d > 1 && guard.expired())) {
            break;
        }
        res.best_move = std::move(pair_res.first);
        res.score = pair_res.second;
        res.completed_depth = d;
    }
    return res;
}

// ----------------------------------------------------------------------------
// 6. RHEA (Rolling Horizon Evolutionary Algorithm)
// ----------------------------------------------------------------------------
template <typename Action>
struct RheaResult {
    std::vector<Action> actions;
    double score = 0.0;
};

namespace detail {
template <typename Fn, typename Arg>
auto call_with_optional_rng(Fn& fn, Arg&& arg, XorShift64& rng) {
    if constexpr (std::is_invocable_v<Fn&, Arg&&, XorShift64&>) {
        return fn(std::forward<Arg>(arg), rng);
    } else {
        return fn(std::forward<Arg>(arg));
    }
}
}  // namespace detail

template <typename Action, typename EvalSeqFn, typename MutateFn>
RheaResult<Action> rhea_search(std::vector<Action> init_horizon,
                               EvalSeqFn&& eval_seq,
                               MutateFn&& mutate,
                               const DeadlineGuard& guard,
                               size_t pop_size = 1,
                               uint64_t seed = 42) {
    XorShift64 rng(seed);
    RheaResult<Action> best;
    best.actions = init_horizon;
    best.score = static_cast<double>(eval_seq(best.actions));

    if (guard.expired()) {
        return best;
    }

    if (pop_size <= 1) {
        std::vector<Action> curr = best.actions;
        double curr_score = best.score;
        uint64_t iters = 0;
        while (!guard.check(iters, 31)) {
            std::vector<Action> cand = detail::call_with_optional_rng(mutate, curr, rng);
            const double sc = static_cast<double>(eval_seq(cand));
            if (sc >= curr_score) {
                curr = std::move(cand);
                curr_score = sc;
                if (curr_score > best.score) {
                    best.actions = curr;
                    best.score = curr_score;
                }
            }
            ++iters;
        }
        return best;
    }

    struct Indiv {
        double score;
        std::vector<Action> seq;
    };

    std::vector<Indiv> pop;
    pop.reserve(pop_size);
    pop.push_back(Indiv{best.score, best.actions});
    for (size_t i = 1; i < pop_size; ++i) {
        if (guard.expired()) {
            break;
        }
        std::vector<Action> cand = detail::call_with_optional_rng(mutate, best.actions, rng);
        const double sc = static_cast<double>(eval_seq(cand));
        if (sc > best.score) {
            best.actions = cand;
            best.score = sc;
        }
        pop.push_back(Indiv{sc, std::move(cand)});
    }

    auto sort_pop = [](std::vector<Indiv>& p) {
        std::sort(p.begin(), p.end(), [](const Indiv& a, const Indiv& b) {
            return a.score > b.score;
        });
    };
    sort_pop(pop);

    uint64_t iters = 0;
    while (!guard.check(iters, 15)) {
        const size_t elite_cnt = std::max<size_t>(1, pop.size() / 2);
        std::vector<Indiv> next_pop;
        next_pop.reserve(pop.size());
        next_pop.push_back(pop[0]);

        for (size_t i = 1; i < pop.size(); ++i) {
            if (guard.check(iters, 15)) {
                break;
            }
            const size_t parent_idx = static_cast<size_t>(rng.next_int(elite_cnt));
            std::vector<Action> child =
                detail::call_with_optional_rng(mutate, pop[parent_idx].seq, rng);
            const double sc = static_cast<double>(eval_seq(child));
            if (sc > best.score) {
                best.actions = child;
                best.score = sc;
            }
            next_pop.push_back(Indiv{sc, std::move(child)});
            ++iters;
        }

        sort_pop(next_pop);
        pop = std::move(next_pop);
        ++iters;
    }

    return best;
}

// ----------------------------------------------------------------------------
// 7. MCTS with UCT & Optional Progressive Widening (Flat Node Pool)
// ----------------------------------------------------------------------------
template <typename Action>
struct MctsResult {
    Action best_action{};
    std::vector<std::pair<Action, int>> visits;
};

struct DefaultPrior {
    template <typename State, typename Action>
    double operator()(const State&, const Action&) const {
        return 0.0;
    }
};

template <typename State,
          typename LegalFn,
          typename StepFn,
          typename RolloutFn,
          typename PriorFn = DefaultPrior>
auto mcts_uct(State root_state,
              LegalFn&& legal_actions,
              StepFn&& step_fn,
              RolloutFn&& rollout_fn,
              const DeadlineGuard& guard,
              double c_uct = 1.414,
              double pw_c = 0.0,
              double pw_alpha = 0.5,
              PriorFn&& prior_fn = DefaultPrior{},
              uint64_t seed = 42) {
    using ActionVec = std::decay_t<std::invoke_result_t<LegalFn&, const State&>>;
    using Action = typename ActionVec::value_type;

    struct Node {
        State state;
        double step_reward = 0.0;
        bool done = false;
        std::vector<Action> actions;
        std::vector<std::pair<Action, int>> children;
        int visits = 0;
        double value_sum = 0.0;
    };

    auto build_actions = [&](const State& st) -> std::vector<Action> {
        auto raw = legal_actions(st);
        std::vector<Action> acts(raw.begin(), raw.end());
        if (pw_c > 0.0 && acts.size() > 1 && !std::is_same_v<std::decay_t<PriorFn>, DefaultPrior>) {
            std::stable_sort(acts.begin(), acts.end(), [&](const Action& a, const Action& b) {
                return static_cast<double>(prior_fn(st, a)) > static_cast<double>(prior_fn(st, b));
            });
        }
        return acts;
    };

    std::vector<Action> root_acts = build_actions(root_state);
    MctsResult<Action> result;
    if (root_acts.empty()) {
        return result;
    }

    if (guard.expired()) {
        result.best_action = root_acts[0];
        for (const auto& a : root_acts) {
            result.visits.emplace_back(a, 0);
        }
        return result;
    }

    XorShift64 rng(seed);
    std::vector<Node> nodes;
    nodes.reserve(4096);
    nodes.push_back(Node{std::move(root_state), 0.0, false, std::move(root_acts), {}, 0, 0.0});

    std::vector<int> path;
    path.reserve(64);

    uint64_t iters = 0;
    while (!guard.check(iters, 31)) {
        int node_idx = 0;
        path.clear();
        path.push_back(0);
        double cum_reward = 0.0;

        while (!nodes[node_idx].done && !nodes[node_idx].actions.empty()) {
            const size_t total_acts = nodes[node_idx].actions.size();
            size_t cap = total_acts;
            if (pw_c > 0.0) {
                const int v_safe = std::max(1, nodes[node_idx].visits);
                const size_t pw_cap = static_cast<size_t>(
                    std::max(1.0, std::floor(pw_c * std::pow(static_cast<double>(v_safe), pw_alpha))));
                cap = std::min(total_acts, pw_cap);
            }

            if (nodes[node_idx].children.size() < cap) {
                const size_t act_pos = nodes[node_idx].children.size();
                Action act = nodes[node_idx].actions[act_pos];
                auto step_out = step_fn(nodes[node_idx].state, act);
                State next_st = std::move(std::get<0>(step_out));
                const double step_r = static_cast<double>(std::get<1>(step_out));
                const bool done = static_cast<bool>(std::get<2>(step_out));

                cum_reward += step_r;
                std::vector<Action> next_acts = done ? std::vector<Action>{} : build_actions(next_st);

                const int child_idx = static_cast<int>(nodes.size());
                nodes.push_back(Node{std::move(next_st), step_r, done, std::move(next_acts), {}, 0, 0.0});
                nodes[node_idx].children.emplace_back(std::move(act), child_idx);
                path.push_back(child_idx);
                node_idx = child_idx;
                break;
            }

            const double log_n = std::log(static_cast<double>(std::max(1, nodes[node_idx].visits)));
            int best_child = nodes[node_idx].children[0].second;
            double best_uct = -std::numeric_limits<double>::infinity();

            for (const auto& ch_pair : nodes[node_idx].children) {
                const int ch_idx = ch_pair.second;
                const Node& ch = nodes[ch_idx];
                double uct = 0.0;
                if (ch.visits == 0) {
                    uct = std::numeric_limits<double>::infinity();
                } else {
                    const double mean_v = ch.value_sum / static_cast<double>(ch.visits);
                    uct = mean_v + c_uct * std::sqrt(log_n / static_cast<double>(ch.visits));
                }
                if (uct > best_uct) {
                    best_uct = uct;
                    best_child = ch_idx;
                }
            }

            cum_reward += nodes[best_child].step_reward;
            node_idx = best_child;
            path.push_back(node_idx);
        }

        const double rollout_v = static_cast<double>(
            detail::call_with_optional_rng(rollout_fn, nodes[node_idx].state, rng));
        const double total_v = cum_reward + rollout_v;

        for (int p_idx : path) {
            nodes[p_idx].visits += 1;
            nodes[p_idx].value_sum += total_v;
        }
        ++iters;
    }

    const Node& root = nodes[0];
    result.best_action = root.actions[0];
    int best_visits = -1;
    double best_mean = -std::numeric_limits<double>::infinity();

    std::vector<int> visit_counts(root.actions.size(), 0);
    for (size_t i = 0; i < root.children.size(); ++i) {
        const int ch_idx = root.children[i].second;
        const int vis = nodes[ch_idx].visits;
        visit_counts[i] = vis;
        const double mean_v = vis > 0
                                  ? (nodes[ch_idx].value_sum / static_cast<double>(vis))
                                  : -std::numeric_limits<double>::infinity();
        if (vis > best_visits || (vis == best_visits && mean_v > best_mean)) {
            best_visits = vis;
            best_mean = mean_v;
            result.best_action = root.actions[i];
        }
    }

    result.visits.reserve(root.actions.size());
    for (size_t i = 0; i < root.actions.size(); ++i) {
        result.visits.emplace_back(root.actions[i], visit_counts[i]);
    }
    return result;
}

// ----------------------------------------------------------------------------
// 8. Simultaneous-Turn Regret Matching (Zero-Sum Matrix Nash Equilibrium)
// ----------------------------------------------------------------------------
inline std::pair<std::vector<double>, std::vector<double>> regret_matching(
    const std::vector<std::vector<double>>& payoff_matrix,
    int iterations = 200) {
    const size_t m = payoff_matrix.size();
    if (m == 0) {
        return {{}, {}};
    }
    const size_t n = payoff_matrix[0].size();
    if (n == 0) {
        return {{}, {}};
    }

    if (iterations <= 0) {
        return {std::vector<double>(m, 1.0 / static_cast<double>(m)),
                std::vector<double>(n, 1.0 / static_cast<double>(n))};
    }

    std::vector<double> row_regret(m, 0.0);
    std::vector<double> col_regret(n, 0.0);
    std::vector<double> row_sum(m, 0.0);
    std::vector<double> col_sum(n, 0.0);
    std::vector<double> p(m, 0.0);
    std::vector<double> q(n, 0.0);
    std::vector<double> row_u(m, 0.0);

    auto normalize_pos = [](const std::vector<double>& regrets, std::vector<double>& out) {
        double total = 0.0;
        for (size_t i = 0; i < regrets.size(); ++i) {
            const double val = regrets[i] > 0.0 ? regrets[i] : 0.0;
            out[i] = val;
            total += val;
        }
        if (total > 0.0) {
            const double inv = 1.0 / total;
            for (double& x : out) {
                x *= inv;
            }
        } else {
            const double inv = 1.0 / static_cast<double>(regrets.size());
            std::fill(out.begin(), out.end(), inv);
        }
    };

    for (int it = 0; it < iterations; ++it) {
        normalize_pos(row_regret, p);
        normalize_pos(col_regret, q);

        for (size_t i = 0; i < m; ++i) {
            row_sum[i] += p[i];
        }
        for (size_t j = 0; j < n; ++j) {
            col_sum[j] += q[j];
        }

        double ev = 0.0;
        for (size_t i = 0; i < m; ++i) {
            double u_i = 0.0;
            for (size_t j = 0; j < n; ++j) {
                u_i += payoff_matrix[i][j] * q[j];
            }
            row_u[i] = u_i;
            ev += p[i] * u_i;
        }

        for (size_t i = 0; i < m; ++i) {
            row_regret[i] += row_u[i] - ev;
        }
        for (size_t j = 0; j < n; ++j) {
            double row_pay_j = 0.0;
            for (size_t i = 0; i < m; ++i) {
                row_pay_j += p[i] * payoff_matrix[i][j];
            }
            col_regret[j] += ev - row_pay_j;
        }
    }

    const double inv_it = 1.0 / static_cast<double>(iterations);
    for (double& x : row_sum) {
        x *= inv_it;
    }
    for (double& x : col_sum) {
        x *= inv_it;
    }
    return {std::move(row_sum), std::move(col_sum)};
}

// ----------------------------------------------------------------------------
// 9. Simultaneous-Turn Decoupled UCT (DUCT)
// ----------------------------------------------------------------------------
template <typename Action>
struct DuctResult {
    Action best_action{};
    std::vector<std::pair<Action, int>> visits;
};

template <typename State,
          typename MyActionsFn,
          typename OppActionsFn,
          typename StepFn,
          typename RolloutFn>
auto duct_search(State root_state,
                 MyActionsFn&& my_actions,
                 OppActionsFn&& opp_actions,
                 StepFn&& step_fn,
                 RolloutFn&& rollout_fn,
                 const DeadlineGuard& guard,
                 double c_uct = 1.414,
                 uint64_t seed = 42) {
    using MyVec = std::decay_t<std::invoke_result_t<MyActionsFn&, const State&>>;
    using OppVec = std::decay_t<std::invoke_result_t<OppActionsFn&, const State&>>;
    using Action = typename MyVec::value_type;
    using OppAction = typename OppVec::value_type;

    struct Node {
        State state;
        double cum_reward = 0.0;
        bool done = false;
        std::vector<Action> my_acts;
        std::vector<OppAction> opp_acts;
        std::vector<int> my_visits;
        std::vector<double> my_val;
        std::vector<int> opp_visits;
        std::vector<double> opp_val;
        std::unordered_map<uint64_t, int> children;
        int visits = 0;
    };

    auto make_node = [&](State st, double cum_r, bool done) -> Node {
        Node nd;
        nd.state = std::move(st);
        nd.cum_reward = cum_r;
        nd.done = done;
        if (!done) {
            auto ma = my_actions(nd.state);
            auto oa = opp_actions(nd.state);
            nd.my_acts.assign(ma.begin(), ma.end());
            nd.opp_acts.assign(oa.begin(), oa.end());
            nd.my_visits.assign(nd.my_acts.size(), 0);
            nd.my_val.assign(nd.my_acts.size(), 0.0);
            nd.opp_visits.assign(nd.opp_acts.size(), 0);
            nd.opp_val.assign(nd.opp_acts.size(), 0.0);
        }
        return nd;
    };

    Node root_node = make_node(std::move(root_state), 0.0, false);
    DuctResult<Action> result;
    if (root_node.my_acts.empty()) {
        return result;
    }
    if (root_node.opp_acts.empty() || guard.expired()) {
        result.best_action = root_node.my_acts[0];
        for (const auto& a : root_node.my_acts) {
            result.visits.emplace_back(a, 0);
        }
        return result;
    }

    XorShift64 rng(seed);
    std::vector<Node> nodes;
    nodes.reserve(2048);
    nodes.push_back(std::move(root_node));

    auto select_arm = [&](const std::vector<int>& visits_arr,
                          const std::vector<double>& val_arr,
                          int total_n) -> size_t {
        std::vector<size_t> unvisited;
        for (size_t i = 0; i < visits_arr.size(); ++i) {
            if (visits_arr[i] == 0) {
                unvisited.push_back(i);
            }
        }
        if (!unvisited.empty()) {
            return unvisited[static_cast<size_t>(rng.next_int(unvisited.size()))];
        }
        const double log_n = std::log(static_cast<double>(std::max(1, total_n)));
        size_t best_i = 0;
        double best_u = -std::numeric_limits<double>::infinity();
        for (size_t i = 0; i < visits_arr.size(); ++i) {
            const double v = static_cast<double>(visits_arr[i]);
            const double u = (val_arr[i] / v) + c_uct * std::sqrt(log_n / v);
            if (u > best_u) {
                best_u = u;
                best_i = i;
            }
        }
        return best_i;
    };

    struct TraceStep {
        int node_idx;
        size_t mi;
        size_t oj;
    };
    std::vector<TraceStep> trace;
    trace.reserve(64);

    uint64_t iters = 0;
    while (!guard.check(iters, 31)) {
        int node_idx = 0;
        trace.clear();

        while (!nodes[node_idx].done && !nodes[node_idx].my_acts.empty() &&
               !nodes[node_idx].opp_acts.empty()) {
            const size_t mi = select_arm(nodes[node_idx].my_visits, nodes[node_idx].my_val, nodes[node_idx].visits);
            const size_t oj = select_arm(nodes[node_idx].opp_visits, nodes[node_idx].opp_val, nodes[node_idx].visits);
            trace.push_back(TraceStep{node_idx, mi, oj});

            const uint64_t key = (static_cast<uint64_t>(mi) << 32) | static_cast<uint32_t>(oj);
            auto it = nodes[node_idx].children.find(key);
            if (it == nodes[node_idx].children.end()) {
                auto step_out = step_fn(nodes[node_idx].state,
                                        nodes[node_idx].my_acts[mi],
                                        nodes[node_idx].opp_acts[oj]);
                State ns = std::move(std::get<0>(step_out));
                const double r01 = static_cast<double>(std::get<1>(step_out));
                const bool done = static_cast<bool>(std::get<2>(step_out));
                const double next_cum = nodes[node_idx].cum_reward + r01;

                const int child_idx = static_cast<int>(nodes.size());
                nodes.push_back(make_node(std::move(ns), next_cum, done));
                nodes[node_idx].children.emplace(key, child_idx);
                node_idx = child_idx;
                break;
            }
            node_idx = it->second;
        }

        double val = 0.0;
        if (nodes[node_idx].done && nodes[node_idx].cum_reward != 0.0) {
            val = nodes[node_idx].cum_reward;
        } else {
            val = nodes[node_idx].cum_reward +
                  static_cast<double>(
                      detail::call_with_optional_rng(rollout_fn, nodes[node_idx].state, rng));
        }

        const double opp_v = 1.0 - val;
        for (const TraceStep& ts : trace) {
            Node& nd = nodes[ts.node_idx];
            nd.visits += 1;
            nd.my_visits[ts.mi] += 1;
            nd.my_val[ts.mi] += val;
            nd.opp_visits[ts.oj] += 1;
            nd.opp_val[ts.oj] += opp_v;
        }
        ++iters;
    }

    const Node& root = nodes[0];
    size_t best_idx = 0;
    int best_vis = -1;
    double best_mean = -std::numeric_limits<double>::infinity();

    result.visits.reserve(root.my_acts.size());
    for (size_t i = 0; i < root.my_acts.size(); ++i) {
        const int v = root.my_visits[i];
        result.visits.emplace_back(root.my_acts[i], v);
        const double mean_v = v > 0
                                  ? (root.my_val[i] / static_cast<double>(v))
                                  : -std::numeric_limits<double>::infinity();
        if (v > best_vis || (v == best_vis && mean_v > best_mean)) {
            best_vis = v;
            best_mean = mean_v;
            best_idx = i;
        }
    }
    result.best_action = root.my_acts[best_idx];
    return result;
}

// ----------------------------------------------------------------------------
// 10. Optimization Metaheuristics: LAHC, Tabu Search, LNS, Chokudai Search
// ----------------------------------------------------------------------------
template <typename Sol>
struct OptResult {
    Sol best{};
    double score = 0.0;
    uint64_t iters = 0;
};

template <typename Sol, typename ScoreFn, typename MutateFn>
OptResult<Sol> late_acceptance_hill_climbing(Sol init_sol,
                                             ScoreFn&& score_fn,
                                             MutateFn&& mutate_fn,
                                             const DeadlineGuard& guard,
                                             size_t history_len = 50,
                                             bool maximize = true,
                                             uint64_t seed = 42) {
    XorShift64 rng(seed);
    Sol curr = std::move(init_sol);
    double curr_score = static_cast<double>(score_fn(curr));

    OptResult<Sol> res;
    res.best = curr;
    res.score = curr_score;

    const size_t hist_size = std::max<size_t>(1, history_len);
    std::vector<double> history(hist_size, curr_score);

    uint64_t iters = 0;
    while (!guard.check(iters, 63)) {
        Sol cand = detail::call_with_optional_rng(mutate_fn, curr, rng);
        const double cand_score = static_cast<double>(score_fn(cand));
        const size_t v = static_cast<size_t>(iters % hist_size);

        const bool accept = maximize
                                ? (cand_score >= curr_score || cand_score >= history[v])
                                : (cand_score <= curr_score || cand_score <= history[v]);
        if (accept) {
            curr = std::move(cand);
            curr_score = cand_score;
            const bool strictly_better = maximize ? (curr_score > res.score) : (curr_score < res.score);
            if (strictly_better) {
                res.best = curr;
                res.score = curr_score;
            }
        }

        history[v] = curr_score;
        ++iters;
    }

    res.iters = iters;
    return res;
}

template <typename Sol, typename ScoreFn, typename NeighborsFn>
OptResult<Sol> tabu_search(Sol init_sol,
                           ScoreFn&& score_fn,
                           NeighborsFn&& neighbors_fn,
                           const DeadlineGuard& guard,
                           size_t tenure = 7,
                           bool maximize = true) {
    using NeighborVec = std::decay_t<std::invoke_result_t<NeighborsFn&, const Sol&>>;
    using PairType = typename NeighborVec::value_type;
    using MoveKey = typename PairType::first_type;

    Sol curr = std::move(init_sol);
    double curr_score = static_cast<double>(score_fn(curr));

    OptResult<Sol> res;
    res.best = curr;
    res.score = curr_score;

    std::map<MoveKey, uint64_t> tabu_until;
    const uint64_t safe_tenure = static_cast<uint64_t>(std::max<size_t>(1, tenure));
    uint64_t iters = 0;

    while (!guard.expired()) {
        auto neighbors = neighbors_fn(curr);
        if (neighbors.empty()) {
            break;
        }

        bool found_admissible = false;
        MoveKey best_adm_key{};
        Sol best_adm_sol{};
        double best_adm_score = maximize
                                    ? -std::numeric_limits<double>::infinity()
                                    : std::numeric_limits<double>::infinity();

        bool found_any = false;
        MoveKey best_any_key{};
        Sol best_any_sol{};
        double best_any_score = best_adm_score;

        uint64_t inner = 0;
        for (auto& nb : neighbors) {
            if (guard.check(inner, 63)) {
                break;
            }
            ++inner;

            const double sc = static_cast<double>(score_fn(nb.second));
            const bool better_any = maximize ? (sc > best_any_score) : (sc < best_any_score);
            if (!found_any || better_any) {
                found_any = true;
                best_any_key = nb.first;
                best_any_sol = nb.second;
                best_any_score = sc;
            }

            const auto t_it = tabu_until.find(nb.first);
            const bool is_tabu = (t_it != tabu_until.end() && t_it->second > iters);
            const bool aspiration = maximize ? (sc > res.score) : (sc < res.score);
            if (!is_tabu || aspiration) {
                const bool better_adm = maximize ? (sc > best_adm_score) : (sc < best_adm_score);
                if (!found_admissible || better_adm) {
                    found_admissible = true;
                    best_adm_key = std::move(nb.first);
                    best_adm_sol = std::move(nb.second);
                    best_adm_score = sc;
                }
            }
        }

        if (!found_any) {
            break;
        }

        if (found_admissible) {
            tabu_until[best_adm_key] = iters + safe_tenure;
            curr = std::move(best_adm_sol);
            curr_score = best_adm_score;
        } else {
            tabu_until[best_any_key] = iters + safe_tenure;
            curr = std::move(best_any_sol);
            curr_score = best_any_score;
        }

        if (maximize ? (curr_score > res.score) : (curr_score < res.score)) {
            res.best = curr;
            res.score = curr_score;
        }

        ++iters;
        if ((iters & 255ULL) == 0ULL) {
            for (auto it = tabu_until.begin(); it != tabu_until.end();) {
                if (it->second <= iters) {
                    it = tabu_until.erase(it);
                } else {
                    ++it;
                }
            }
        }
    }

    res.iters = iters;
    return res;
}

template <typename Sol, typename ScoreFn, typename RuinFn, typename RepairFn>
OptResult<Sol> large_neighborhood_search(Sol init_sol,
                                         ScoreFn&& score_fn,
                                         RuinFn&& ruin_fn,
                                         RepairFn&& repair_fn,
                                         const DeadlineGuard& guard,
                                         bool maximize = true,
                                         double accept_worse_prob = 0.0,
                                         uint64_t seed = 42) {
    XorShift64 rng(seed);
    Sol curr = std::move(init_sol);
    double curr_score = static_cast<double>(score_fn(curr));

    OptResult<Sol> res;
    res.best = curr;
    res.score = curr_score;

    uint64_t iters = 0;
    while (!guard.check(iters, 15)) {
        auto partial = detail::call_with_optional_rng(ruin_fn, curr, rng);
        Sol cand = detail::call_with_optional_rng(repair_fn, std::move(partial), rng);
        const double cand_score = static_cast<double>(score_fn(cand));

        const bool improved = maximize ? (cand_score >= curr_score) : (cand_score <= curr_score);
        if (improved || (accept_worse_prob > 0.0 && rng.next_double() < accept_worse_prob)) {
            curr = std::move(cand);
            curr_score = cand_score;
            if (maximize ? (curr_score > res.score) : (curr_score < res.score)) {
                res.best = curr;
                res.score = curr_score;
            }
        }
        ++iters;
    }

    res.iters = iters;
    return res;
}

template <typename State, typename ExpandFn, typename EvalFn>
auto chokudai_search(State root,
                     ExpandFn&& expand_fn,
                     EvalFn&& eval_fn,
                     int max_depth,
                     const DeadlineGuard& guard,
                     size_t beam_width = 4) {
    using ExpandVec = std::decay_t<std::invoke_result_t<ExpandFn&, const State&>>;
    using PairType = typename ExpandVec::value_type;
    using Action = typename PairType::first_type;

    if (max_depth <= 0 || beam_width == 0) {
        return std::vector<Action>{};
    }

    struct Node {
        double score;
        uint64_t uid;
        State state;
        std::vector<Action> path;

        bool operator<(const Node& other) const {
            if (score != other.score) {
                return score < other.score;
            }
            return uid > other.uid;
        }
    };

    const size_t depth_cnt = static_cast<size_t>(max_depth);
    std::vector<std::priority_queue<Node>> queues(depth_cnt + 1);
    uint64_t uid = 0;

    queues[0].push(Node{static_cast<double>(eval_fn(root)), uid++, std::move(root), {}});

    size_t best_depth = 0;
    double best_path_score = -std::numeric_limits<double>::infinity();
    std::vector<Action> best_path;

    uint64_t iters = 0;
    while (!guard.expired()) {
        bool progressed = false;
        for (size_t d = 0; d < depth_cnt; ++d) {
            if (queues[d].empty()) {
                continue;
            }
            size_t popped = 0;
            while (!queues[d].empty() && popped < beam_width) {
                if (guard.check(iters, 31)) {
                    break;
                }
                Node cur = std::move(const_cast<Node&>(queues[d].top()));
                queues[d].pop();
                ++popped;

                auto children = expand_fn(cur.state);
                for (auto& ch : children) {
                    if (guard.check(iters, 31)) {
                        break;
                    }
                    ++iters;

                    const double sc = static_cast<double>(eval_fn(ch.second));
                    std::vector<Action> next_path = cur.path;
                    next_path.push_back(std::move(ch.first));

                    if ((d + 1) > best_depth || ((d + 1) == best_depth && sc > best_path_score)) {
                        best_depth = d + 1;
                        best_path_score = sc;
                        best_path = next_path;
                    }

                    queues[d + 1].push(Node{sc, uid++, std::move(ch.second), std::move(next_path)});
                    progressed = true;
                }
                if (guard.check(iters, 31)) {
                    break;
                }
            }
            if (guard.check(iters, 31)) {
                break;
            }
        }
        if (!progressed) {
            break;
        }
    }

    if (!queues[depth_cnt].empty()) {
        return queues[depth_cnt].top().path;
    }
    return best_path;
}

}  // namespace cg

#endif  // CG_ADVANCED_ALGORITHMS_HPP
