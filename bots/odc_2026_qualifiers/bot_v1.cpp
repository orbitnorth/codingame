#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <vector>

using namespace std;

static constexpr int MAXN = 90;

struct State {
    int n = 0;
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
    if (my_ctrl == N) return 1e9;
    if (my_tot == 0) return -1e9;

    double ctrl_w = (turns_left <= 4) ? 260.0 : 120.0;
    double unit_w = (turns_left <= 2) ? 1.0 : 9.0;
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
                score -= (s.my_u[p] == 1) ? 40.0 : 16.0;
            } else if (mn > on) {
                score += 14.0;
            } else {
                score += 5.0;
            }
            int excess = (int)s.my_u[p] - (int)s.opp_u[p] - 1;
            if (excess > 2 && on == 0 && (deg < 6 || turns_left <= 2)) {
                score -= excess * 2.5;
            }
        } else if (c[p] == -1) {
            if (mn > on) {
                score += (s.opp_u[p] == 1) ? 34.0 : 14.0;
            }
        } else {
            if (mn > on) score += 5.0;
        }

        if (turns_left > 2 && deg >= 6) {
            double hub_val = (deg - 5) * 18.0;
            if (s.my_u[p] >= 5) score += hub_val;
            else if (s.my_u[p] > 0) score += hub_val * (s.my_u[p] / 5.0) * 0.7;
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

vector<array<int8_t, 5>> gen_assigns(const State& s, bool for_me, int turns_left) {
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

        val = deg * 3.5 + leverage * 6.0;
        if (diff == 0) val += 42.0;
        else if (diff >= -4 && diff < 0) val += 38.0 / (-diff + 1);
        else if (diff == 1 && on >= mn) val += 34.0;
        if (deg >= 6 && u_me < 5 && turns_left > 3) val += (deg - 5) * 9.0;
        val += min(tol, 4) * 1.5;
        scored.push_back({val, p});
    }

    if (scored.empty()) return {{0, 0, 0, 0, 0}};
    sort(scored.begin(), scored.end(), [](auto& a, auto& b) { return a.first > b.first; });

    int k = min((int)scored.size(), 7);
    vector<array<int8_t, 5>> plans;

    for (int i = 0; i < min(4, k); ++i) {
        int8_t p = (int8_t)scored[i].second;
        plans.push_back({p, p, p, p, p});
        for (int j = 0; j < min(4, k); ++j) {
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

Move choose_move(const State& root, int turns_left, chrono::steady_clock::time_point deadline) {
    auto my_assigns = gen_assigns(root, true, turns_left);
    auto opp_assigns = gen_assigns(root, false, turns_left);

    vector<Move> opp_moves;
    for (int i = 0; i < min((int)opp_assigns.size(), 3); ++i) {
        Move om;
        om.a = opp_assigns[i];
        om.spread = pick_best_spread(root, om.a, false, turns_left);
        opp_moves.push_back(om);
    }
    if (opp_moves.empty()) opp_moves.push_back(Move{});

    struct Cand {
        double score;
        Move m;
        State next_s;
    };
    vector<Cand> cands;

    for (const auto& pl : my_assigns) {
        if (chrono::steady_clock::now() > deadline) break;
        array<int, MAXN> extra{};
        for (int i = 0; i < 5; ++i) ++extra[pl[i]];

        vector<int8_t> sp_list = {-1};
        vector<pair<int, int8_t>> hubs;
        for (int p = 0; p < N; ++p) {
            if (root.my_u[p] + extra[p] >= 5 && !(root.my_u[p] >= 5 && extra[p] >= 3)) {
                hubs.push_back({(int)adj[p].size(), (int8_t)p});
            }
        }
        sort(hubs.rbegin(), hubs.rend());
        for (int i = 0; i < min((int)hubs.size(), 3); ++i) sp_list.push_back(hubs[i].second);

        for (int8_t sp : sp_list) {
            if (chrono::steady_clock::now() > deadline) break;
            Move mm{pl, sp};
            // Evaluate worst-case (maximin) across top opponent responses
            double worst = 1e18;
            State best_opp_s = root;
            for (const auto& om : opp_moves) {
                State ns = root;
                step_state(ns, mm, om);
                double sc = eval_state(ns, turns_left - 1);
                if (sc < worst) {
                    worst = sc;
                    best_opp_s = ns;
                }
            }
            cands.push_back({worst, mm, best_opp_s});
        }
    }

    if (cands.empty()) return Move{my_assigns[0], -1};
    sort(cands.begin(), cands.end(), [](const Cand& a, const Cand& b) { return a.score > b.score; });

    if (turns_left <= 1) return cands[0].m;

    // Multi-turn rollout on top 10 candidates
    double best_roll = -1e18;
    Move best_m = cands[0].m;
    int top_c = min((int)cands.size(), 10);
    for (int i = 0; i < top_c; ++i) {
        if (chrono::steady_clock::now() > deadline) break;
        State cur = cands[i].next_s;
        double r_sc = cands[i].score;
        for (int d = 1; d < min(4, turns_left); ++d) {
            if (chrono::steady_clock::now() > deadline) break;
            auto ma = gen_assigns(cur, true, turns_left - d);
            auto oa = gen_assigns(cur, false, turns_left - d);
            Move mm{ma[0], pick_best_spread(cur, ma[0], true, turns_left - d)};
            Move om{oa[0], pick_best_spread(cur, oa[0], false, turns_left - d)};
            step_state(cur, mm, om);
            r_sc = eval_state(cur, turns_left - d - 1);
        }
        if (r_sc > best_roll) {
            best_roll = r_sc;
            best_m = cands[i].m;
        }
    }
    return best_m;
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

    int turn = 0;
    while (true) {
        State s;
        s.n = N;
        int mu, mt, ou, ot, ca;
        if (!(cin >> mu >> mt >> ou >> ot >> ca)) break;
        auto start = chrono::steady_clock::now();
        auto deadline = start + chrono::milliseconds(turn == 0 ? 850 : 36);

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
