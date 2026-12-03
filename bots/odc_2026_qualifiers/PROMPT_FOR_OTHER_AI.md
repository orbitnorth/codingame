I am competing in CodinGame "ODC Champions 2026 Qualifications" (Bot Programming, 1v1 on an undirected graph, 50ms per turn, 1000ms turn 1). Write a significantly stronger single-file C++17 bot to beat Top-10 / Rank #1 bots.

## Exact Rules & I/O
- Undirected graph: `16 <= planetCount <= 90`, `10 <= edgeCount <= 200`. Game lasts `N = planetCount` turns (or until one player controls all planets or has 0 units left).
- Control: `myUnits > otherUnits` -> you control the planet (equal = neutral).
- Init: `planetCount edgeCount`, then `edgeCount` lines `planetA planetB`. Before turn 1, both players already assigned 5 units to their starting planet (so starting planet has `tolerance = 4` for its owner, `5` for opponent).
- Turn input: `planetCount` lines of `myUnits myTolerance otherUnits otherTolerance canAssign` (`canAssign == 1` iff `myTolerance > 0` and (`myUnits > 0` or neighbor to a planet you control)).
- Turn output: 5 lines of planet IDs (units to assign; invalid/out-of-reach ignored, must still output 5 lines), then 1 line: planet ID to **spread** from, or `NONE`.
- Turn resolution order:
  1. Both players assign 5 units. **Tolerance decreases by 1 per turn per planet touched** (putting 1..5 units on the same planet in one turn costs only 1 tolerance!).
  2. Unit spread: sacrifices 5 units from chosen planet (if `units >= 5`) to spawn 1 unit on **each** neighbor, regardless of degree. Does NOT cost tolerance and works even on `tolerance == 0` planets.
  3. Neighbor-majority attrition: any planet with `opp_controlled_neighbors > my_controlled_neighbors` loses 1 of your units.

## Key Insights From Top-Ranked Match Logs (Rank #1-#3)
1. **Unit Factories (`deg >= 6`):** Spreading from a planet with `deg >= 6` creates `deg - 5` net free units per turn with 0 tolerance cost. `deg == 5` is unit-neutral while expanding to 5 neighbors.
2. **Tolerance Discipline:** Concentrated splits (`5`, `4+1`, `3+2`, `3+1+1`, `2+2+1`, `2+1+1+1`) preserve tolerance and win contested hubs; avoid 5x1-unit sprinkles in early/mid game.
3. **Attrition Cascades:** Flipping one central bridge node can flip `opp_nbrs > my_nbrs` across multiple neighbors at once.
4. **What Top-3 Bots Do:**
   - On Turns 1-3, they aggressively spread from their starting planet / high-degree neighbors to flood reachable planets, while concentrating 3-5 units onto central bridge hubs.
   - Our current C++17 Beam Search bot (`W=28, D=6`) is **Rank ~#60 / 236** (56.5% winrate, beat Rank #2 `Pikathu` 23-19 once, but loses on big graphs where Top-3 bots out-expand in the midgame and predict opponent responses better).

## Current Best C++17 Bot
Improve the search (e.g., better opponent modeling, MCTS/UCT or deeper Beam Search + transposition/Zobrist or better graph centrality / bridge / Voronoi / endgame solver) within 35ms/turn:

```cpp
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <vector>

using namespace std;

static constexpr int MAXN = 90;

struct State {
    array<uint8_t, MAXN> my_u{};
    array<uint8_t, MAXN> my_t{};
    array<uint8_t, MAXN> opp_u{};
    array<uint8_t, MAXN> opp_t{};
};

struct Move {
    array<int8_t, 5> a{};
    int8_t spread = -1;
};

int N, M;
vector<vector<int>> adj;
array<int, MAXN> deg2{};

inline int ctrl(const State& s, int p) {
    if (s.my_u[p] > s.opp_u[p]) return 1;
    if (s.opp_u[p] > s.my_u[p]) return -1;
    return 0;
}

double eval_state(const State& s, int turns_left) {
    int my_ctrl = 0, opp_ctrl = 0;
    int my_tot = 0, opp_tot = 0;
    array<int8_t, MAXN> c{};
    for (int p = 0; p < N; ++p) {
        my_tot += s.my_u[p];
        opp_tot += s.opp_u[p];
        if (s.my_u[p] > s.opp_u[p]) {
            c[p] = 1;
            ++my_ctrl;
        } else if (s.opp_u[p] > s.my_u[p]) {
            c[p] = -1;
            ++opp_ctrl;
        }
    }
    if (my_ctrl == N) return 1e9 + turns_left * 1000.0;
    if (my_tot == 0) return -1e9;
    if (opp_tot == 0) return 1e9 + turns_left * 1000.0;

    if (turns_left <= 0) {
        return (my_ctrl - opp_ctrl) * 10000.0 + (my_tot - opp_tot) * 0.1;
    }

    double ctrl_w = (turns_left <= 4) ? 260.0 : 120.0;
    double unit_w = (turns_left <= 2) ? 1.0 : 10.0;
    double score = (my_ctrl - opp_ctrl) * ctrl_w + (my_tot - opp_tot) * unit_w;

    for (int p = 0; p < N; ++p) {
        int deg = (int)adj[p].size();
        int mn = 0, on = 0;
        for (int nb : adj[p]) {
            if (c[nb] == 1) ++mn;
            else if (c[nb] == -1) ++on;
        }

        if (c[p] == 1) {
            if (on > mn) {
                score -= (s.my_u[p] == 1) ? 42.0 : 16.0;
            } else if (mn > on) {
                score += 14.0;
            } else {
                score += 5.0;
            }
            // Centrality bonus for holding hubs
            if (turns_left > 3) score += deg * 1.8 + deg2[p] * 0.25;
            int excess = (int)s.my_u[p] - (int)s.opp_u[p] - 1;
            if (excess > 2 && on == 0 && (deg < 5 || turns_left <= 2)) {
                score -= excess * 2.5;
            }
        } else if (c[p] == -1) {
            if (mn > on) {
                score += (s.opp_u[p] == 1) ? 35.0 : 14.0;
            }
            if (turns_left > 3) score -= deg * 1.4;
        } else {
            if (mn > on) score += 5.0;
        }

        if (turns_left > 2 && deg >= 5) {
            double hub_val = (deg == 5) ? 8.0 : (deg - 5) * 18.0;
            if (s.my_u[p] >= 5) score += hub_val;
            else if (s.my_u[p] > 0) score += hub_val * (s.my_u[p] / 5.0) * 0.7;
            if (deg >= 6 && s.opp_u[p] >= 5) {
                score -= (deg - 5) * 14.0;
            }
        }

        if (turns_left > 2) {
            if (s.my_t[p] == 0 && c[p] != 1) score -= 6.0;
            else score += min((int)s.my_t[p], 4) * 2.0;
        }
    }
    return score;
}

void step_state(State& s, const Move& my_m, const Move& opp_m) {
    array<bool, MAXN> my_valid{}, opp_valid{};
    for (int p = 0; p < N; ++p) {
        if (s.my_t[p] > 0) {
            if (s.my_u[p] > 0) my_valid[p] = true;
            else {
                for (int nb : adj[p]) {
                    if (s.my_u[nb] > s.opp_u[nb]) { my_valid[p] = true; break; }
                }
            }
        }
        if (s.opp_t[p] > 0) {
            if (s.opp_u[p] > 0) opp_valid[p] = true;
            else {
                for (int nb : adj[p]) {
                    if (s.opp_u[nb] > s.my_u[nb]) { opp_valid[p] = true; break; }
                }
            }
        }
    }

    array<bool, MAXN> my_touched{}, opp_touched{};
    for (int i = 0; i < 5; ++i) {
        int p = my_m.a[i];
        if (p >= 0 && p < N && my_valid[p]) {
            ++s.my_u[p];
            my_touched[p] = true;
        }
        int q = opp_m.a[i];
        if (q >= 0 && q < N && opp_valid[q]) {
            ++s.opp_u[q];
            opp_touched[q] = true;
        }
    }
    for (int p = 0; p < N; ++p) {
        if (my_touched[p] && s.my_t[p] > 0) --s.my_t[p];
        if (opp_touched[p] && s.opp_t[p] > 0) --s.opp_t[p];
    }

    bool do_my_sp = (my_m.spread >= 0 && my_m.spread < N && s.my_u[my_m.spread] >= 5);
    bool do_opp_sp = (opp_m.spread >= 0 && opp_m.spread < N && s.opp_u[opp_m.spread] >= 5);
    if (do_my_sp) {
        s.my_u[my_m.spread] -= 5;
        for (int nb : adj[my_m.spread]) ++s.my_u[nb];
    }
    if (do_opp_sp) {
        s.opp_u[opp_m.spread] -= 5;
        for (int nb : adj[opp_m.spread]) ++s.opp_u[nb];
    }

    array<int8_t, MAXN> c{};
    for (int p = 0; p < N; ++p) c[p] = (int8_t)ctrl(s, p);

    array<uint8_t, MAXN> m_loss{}, o_loss{};
    for (int p = 0; p < N; ++p) {
        int mn = 0, on = 0;
        for (int nb : adj[p]) {
            if (c[nb] == 1) ++mn;
            else if (c[nb] == -1) ++on;
        }
        if (on > mn && s.my_u[p] > 0) m_loss[p] = 1;
        if (mn > on && s.opp_u[p] > 0) o_loss[p] = 1;
    }
    for (int p = 0; p < N; ++p) {
        s.my_u[p] -= m_loss[p];
        s.opp_u[p] -= o_loss[p];
    }
}

vector<array<int8_t, 5>> gen_assigns(const State& s, bool for_me, int turns_left, int max_k) {
    vector<pair<double, int>> scored;
    scored.reserve(N);

    array<int8_t, MAXN> c{};
    for (int p = 0; p < N; ++p) c[p] = (int8_t)ctrl(s, p);

    for (int p = 0; p < N; ++p) {
        int tol = for_me ? s.my_t[p] : s.opp_t[p];
        if (tol <= 0) continue;
        int u_me = for_me ? s.my_u[p] : s.opp_u[p];
        int u_op = for_me ? s.opp_u[p] : s.my_u[p];
        int side = for_me ? 1 : -1;

        bool reach = (u_me > 0);
        if (!reach) {
            for (int nb : adj[p]) {
                if (c[nb] == side) { reach = true; break; }
            }
        }
        if (!reach) continue;

        int deg = (int)adj[p].size();
        int diff = u_me - u_op;
        int mn = 0, on = 0;
        for (int nb : adj[p]) {
            if (c[nb] == side) ++mn;
            else if (c[nb] == -side) ++on;
        }

        double val = 0.0;
        if (diff >= 3 || (diff == 2 && on <= mn)) {
            if (!(deg >= 6 && u_me < 5 && turns_left > 3)) {
                val = -100.0 + deg;
                scored.push_back({val, p});
                continue;
            }
        }

        int leverage = 0;
        for (int nb : adj[p]) {
            int nmn = 0, non = 0;
            for (int x : adj[nb]) {
                if (c[x] == side) ++nmn;
                else if (c[x] == -side) ++non;
            }
            if (abs(nmn - non) <= 1) ++leverage;
        }

        val = deg * 3.5 + deg2[p] * 0.35 + leverage * 6.0;
        if (diff == 0) val += 42.0;
        else if (diff >= -4 && diff < 0) val += 38.0 / (-diff + 1);
        else if (diff == 1 && on >= mn) val += 34.0;
        if (deg >= 6 && u_me < 5 && turns_left > 3) val += (deg - 5) * 9.0;
        val += min(tol, 4) * 1.5;
        scored.push_back({val, p});
    }

    if (scored.empty()) return {{0, 0, 0, 0, 0}};
    sort(scored.begin(), scored.end(), [](auto& a, auto& b) { return a.first > b.first; });

    int k = min((int)scored.size(), max_k);
    vector<array<int8_t, 5>> plans;

    int lim = min(4, k);
    for (int i = 0; i < lim; ++i) {
        int8_t p = (int8_t)scored[i].second;
        plans.push_back({p, p, p, p, p});
        for (int j = 0; j < lim; ++j) {
            if (i == j) continue;
            int8_t q = (int8_t)scored[j].second;
            plans.push_back({p, p, p, q, q});
            plans.push_back({p, p, p, p, q});
        }
    }
    if (k >= 3) {
        int8_t p0 = (int8_t)scored[0].second;
        int8_t p1 = (int8_t)scored[1].second;
        int8_t p2 = (int8_t)scored[2].second;
        plans.push_back({p0, p0, p1, p1, p2});
        plans.push_back({p0, p0, p2, p2, p1});
        plans.push_back({p0, p0, p0, p1, p2});
    }
    if (k >= 4) {
        int8_t p0 = (int8_t)scored[0].second;
        int8_t p1 = (int8_t)scored[1].second;
        int8_t p2 = (int8_t)scored[2].second;
        int8_t p3 = (int8_t)scored[3].second;
        plans.push_back({p0, p0, p1, p2, p3});
    }
    if (turns_left <= 2) {
        array<int8_t, 5> snipe{};
        for (int i = 0; i < 5; ++i) snipe[i] = (int8_t)scored[i % scored.size()].second;
        plans.push_back(snipe);
    }

    for (auto& pl : plans) sort(pl.begin(), pl.end());
    sort(plans.begin(), plans.end());
    plans.erase(unique(plans.begin(), plans.end()), plans.end());
    return plans;
}

int8_t pick_best_spread(const State& s, const array<int8_t, 5>& assigns, bool for_me, int turns_left) {
    array<int, MAXN> extra{};
    for (int i = 0; i < 5; ++i) {
        if (assigns[i] >= 0 && assigns[i] < N) ++extra[assigns[i]];
    }
    int8_t best_sp = -1;
    double best_val = 0.0;
    for (int p = 0; p < N; ++p) {
        int u_me = (for_me ? s.my_u[p] : s.opp_u[p]) + extra[p];
        int u_op = (for_me ? s.opp_u[p] : s.my_u[p]);
        if (u_me < 5) continue;
        int deg = (int)adj[p].size();
        int net_units = deg - 5;
        int flips = 0;
        for (int nb : adj[p]) {
            int n_me = for_me ? s.my_u[nb] : s.opp_u[nb];
            int n_op = for_me ? s.opp_u[nb] : s.my_u[nb];
            if (n_me == n_op || n_me == n_op - 1) ++flips;
        }
        double lose_p = (u_me > u_op && u_me - 5 <= u_op) ? 1.0 : 0.0;
        double val = net_units * (turns_left > 2 ? 2.5 : 0.5) + flips * 2.0 - lose_p * 3.5;
        if (val > best_val) {
            best_val = val;
            best_sp = (int8_t)p;
        }
    }
    return best_sp;
}

vector<Move> gen_full_moves(const State& s, bool for_me, int turns_left, int max_k, int max_sp) {
    auto assigns = gen_assigns(s, for_me, turns_left, max_k);
    vector<Move> moves;
    for (const auto& pl : assigns) {
        array<int, MAXN> extra{};
        for (int i = 0; i < 5; ++i) ++extra[pl[i]];

        moves.push_back(Move{pl, -1});
        vector<pair<int, int8_t>> hubs;
        for (int p = 0; p < N; ++p) {
            int u = for_me ? s.my_u[p] : s.opp_u[p];
            if (u + extra[p] >= 5 && !(u >= 5 && extra[p] >= 3)) {
                hubs.push_back({(int)adj[p].size(), (int8_t)p});
            }
        }
        sort(hubs.rbegin(), hubs.rend());
        for (int i = 0; i < min((int)hubs.size(), max_sp); ++i) {
            moves.push_back(Move{pl, hubs[i].second});
        }
    }
    return moves;
}

Move choose_move(const State& root, int turns_left, chrono::steady_clock::time_point deadline) {
    auto my_moves = gen_full_moves(root, true, turns_left, 7, 3);
    auto opp_assigns = gen_assigns(root, false, turns_left, 5);
    Move opp0{opp_assigns[0], pick_best_spread(root, opp_assigns[0], false, turns_left)};
    Move opp1 = (opp_assigns.size() > 1)
        ? Move{opp_assigns[1], pick_best_spread(root, opp_assigns[1], false, turns_left)}
        : opp0;

    struct BeamNode {
        double score;
        State s;
        Move first_move;
    };

    vector<BeamNode> beam;
    beam.reserve(my_moves.size());
    for (const auto& mm : my_moves) {
        if (chrono::steady_clock::now() > deadline) break;
        State ns0 = root;
        step_state(ns0, mm, opp0);
        double sc = eval_state(ns0, turns_left - 1);
        if (opp_assigns.size() > 1) {
            State ns1 = root;
            step_state(ns1, mm, opp1);
            sc = 0.5 * sc + 0.5 * eval_state(ns1, turns_left - 1);
        }
        beam.push_back({sc, ns0, mm});
    }
    if (beam.empty()) return Move{my_moves[0]};

    sort(beam.begin(), beam.end(), [](const BeamNode& a, const BeamNode& b) {
        return a.score > b.score;
    });

    constexpr int BEAM_W = 28;
    if ((int)beam.size() > BEAM_W) beam.resize(BEAM_W);

    int max_depth = min(turns_left - 1, 6);
    for (int d = 1; d <= max_depth; ++d) {
        if (chrono::steady_clock::now() > deadline) break;
        int rem = turns_left - d;
        vector<BeamNode> next_beam;
        next_beam.reserve(BEAM_W * 8);

        for (const auto& node : beam) {
            if (chrono::steady_clock::now() > deadline) break;
            auto m_next = gen_full_moves(node.s, true, rem, 4, 2);
            auto oa = gen_assigns(node.s, false, rem, 4);
            Move om{oa[0], pick_best_spread(node.s, oa[0], false, rem)};
            int lim = min((int)m_next.size(), 6);
            for (int i = 0; i < lim; ++i) {
                State ns = node.s;
                step_state(ns, m_next[i], om);
                next_beam.push_back({eval_state(ns, rem - 1), ns, node.first_move});
            }
        }
        if (next_beam.empty()) break;
        sort(next_beam.begin(), next_beam.end(), [](const BeamNode& a, const BeamNode& b) {
            return a.score > b.score;
        });
        if ((int)next_beam.size() > BEAM_W) next_beam.resize(BEAM_W);
        beam.swap(next_beam);
    }

    return beam[0].first_move;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    if (!(cin >> N >> M)) return 0;
    adj.assign(N, {});
    for (int i = 0; i < M; ++i) {
        int u, v;
        cin >> u >> v;
        adj[u].push_back(v);
        adj[v].push_back(u);
    }
    for (int p = 0; p < N; ++p) {
        int s2 = 0;
        for (int nb : adj[p]) s2 += (int)adj[nb].size();
        deg2[p] = s2;
    }

    int turn = 0;
    while (true) {
        State s;
        int mu, mt, ou, ot, ca;
        if (!(cin >> mu >> mt >> ou >> ot >> ca)) break;
        auto start = chrono::steady_clock::now();
        auto deadline = start + chrono::milliseconds(turn == 0 ? 850 : 35);

        s.my_u[0] = (uint8_t)mu; s.my_t[0] = (uint8_t)mt;
        s.opp_u[0] = (uint8_t)ou; s.opp_t[0] = (uint8_t)ot;
        for (int i = 1; i < N; ++i) {
            cin >> mu >> mt >> ou >> ot >> ca;
            s.my_u[i] = (uint8_t)mu; s.my_t[i] = (uint8_t)mt;
            s.opp_u[i] = (uint8_t)ou; s.opp_t[i] = (uint8_t)ot;
        }

        Move m = choose_move(s, N - turn, deadline);
        for (int i = 0; i < 5; ++i) cout << (int)m.a[i] << '\n';
        if (m.spread < 0) cout << "NONE\n";
        else cout << (int)m.spread << '\n';
        cout.flush();
        ++turn;
    }
    return 0;
}

```

Return a complete, self-contained, single-file C++17 solution (no external libraries) and briefly explain the key algorithmic improvements you made.