#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <vector>

using namespace std;
using TP = chrono::steady_clock::time_point;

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
array<double, MAXN> hub_reach{};
array<double, MAXN> bridge_bonus{};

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
        if (s.my_u[p] > s.opp_u[p]) { c[p] = 1; ++my_ctrl; }
        else if (s.opp_u[p] > s.my_u[p]) { c[p] = -1; ++opp_ctrl; }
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

    if (turns_left > 3) {
        int16_t dm[MAXN], do_[MAXN];
        for (int p = 0; p < N; ++p) { dm[p] = 999; do_[p] = 999; }
        int8_t qm[MAXN], qo[MAXN];
        int hm = 0, tm = 0, ho = 0, to = 0;
        for (int p = 0; p < N; ++p) {
            if (c[p] == 1) { dm[p] = 0; qm[tm++] = (int8_t)p; }
            else if (c[p] == -1) { do_[p] = 0; qo[to++] = (int8_t)p; }
        }
        int maxd = (N > 60 && turns_left > 6) ? 4 : N;
        while (hm < tm) {
            int u = qm[hm++];
            if (dm[u] >= maxd) continue;
            for (int nb : adj[u]) if (dm[nb] > dm[u] + 1) { dm[nb] = dm[u] + 1; qm[tm++] = (int8_t)nb; }
        }
        while (ho < to) {
            int u = qo[ho++];
            if (do_[u] >= maxd) continue;
            for (int nb : adj[u]) if (do_[nb] > do_[u] + 1) { do_[nb] = do_[u] + 1; qo[to++] = (int8_t)nb; }
        }
        int vor = 0, my_reach = 0, opp_reach = 0;
        for (int p = 0; p < N; ++p) {
            if (dm[p] < do_[p]) ++vor;
            else if (do_[p] < dm[p]) --vor;
            if (dm[p] <= 1 && s.my_t[p] > 0) ++my_reach;
            if (do_[p] <= 1 && s.opp_t[p] > 0) ++opp_reach;
        }
        score += vor * 3.0 + (my_reach - opp_reach) * 2.0;
    }

    for (int p = 0; p < N; ++p) {
        int deg = (int)adj[p].size();
        int mn = 0, on = 0;
        for (int nb : adj[p]) {
            if (c[nb] == 1) ++mn;
            else if (c[nb] == -1) ++on;
        }
        if (c[p] == 1) {
            if (on > mn) score -= (s.my_u[p] - s.opp_u[p] == 1) ? 45.0 : 16.0;
            else if (mn > on) score += 14.0;
            else score += 5.0;
            if (on > 0 && (int)s.my_u[p] - (int)s.opp_u[p] >= 2) score += 4.5;
            if (turns_left > 3) score += deg * 1.8 + deg2[p] * 0.25 + hub_reach[p] * 0.7 + bridge_bonus[p];
            int excess = (int)s.my_u[p] - (int)s.opp_u[p] - 1;
            if (excess > 2 && on == 0 && (deg < 5 || turns_left <= 2)) score -= excess * 2.5;
        } else if (c[p] == -1) {
            if (mn > on) score += (s.opp_u[p] - s.my_u[p] == 1) ? 38.0 : 14.0;
            if (turns_left > 3) score -= deg * 1.4;
        } else {
            if (mn > on) score += 5.0;
        }
        if (turns_left > 2 && deg >= 5) {
            double hub_val = (deg == 5) ? 8.0 : (deg - 5) * 18.0;
            if (s.my_u[p] >= 5) score += hub_val;
            else if (s.my_u[p] > 0) score += hub_val * (s.my_u[p] / 5.0) * 0.7;
            if (deg >= 6 && s.opp_u[p] >= 5) score -= (deg - 5) * 14.0;
        }
        if (turns_left > 2) {
            if (s.my_t[p] == 0 && c[p] != 1) score -= 6.0;
            else score += min((int)s.my_t[p], 4) * 2.0;
            if (s.opp_t[p] == 0 && c[p] != -1) score += 6.0;
        }
    }
    return score;
}

void step_state(State& s, const Move& my_m, const Move& opp_m) {
    array<bool, MAXN> my_valid{}, opp_valid{};
    for (int p = 0; p < N; ++p) {
        if (s.my_t[p] > 0) {
            if (s.my_u[p] > 0) my_valid[p] = true;
            else for (int nb : adj[p]) if (s.my_u[nb] > s.opp_u[nb]) { my_valid[p] = true; break; }
        }
        if (s.opp_t[p] > 0) {
            if (s.opp_u[p] > 0) opp_valid[p] = true;
            else for (int nb : adj[p]) if (s.opp_u[nb] > s.my_u[nb]) { opp_valid[p] = true; break; }
        }
    }
    array<bool, MAXN> my_touched{}, opp_touched{};
    for (int i = 0; i < 5; ++i) {
        int p = my_m.a[i];
        if (p >= 0 && p < N && my_valid[p]) { ++s.my_u[p]; my_touched[p] = true; }
        int q = opp_m.a[i];
        if (q >= 0 && q < N && opp_valid[q]) { ++s.opp_u[q]; opp_touched[q] = true; }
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
        if (!reach) for (int nb : adj[p]) if (c[nb] == side) { reach = true; break; }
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
            if (!(deg >= 5 && u_me < 5 && turns_left > 3)) {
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
        val = deg * 3.5 + deg2[p] * 0.35 + hub_reach[p] * 1.1 + bridge_bonus[p] * 1.2 + leverage * 6.0;
        if (diff == 0) val += 42.0;
        else if (diff >= -4 && diff < 0) val += 38.0 / (-diff + 1);
        else if (diff == 1 && on >= mn) val += 34.0;
        if (deg >= 5 && u_me < 5 && turns_left > 3) {
            val += (deg - 4) * 6.0;
            if (5 - u_me <= 2) val += 8.0;
        }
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
            plans.push_back({p, p, q, q, q});
        }
    }
    if (k >= 3) {
        int8_t p0 = (int8_t)scored[0].second, p1 = (int8_t)scored[1].second, p2 = (int8_t)scored[2].second;
        plans.push_back({p0, p0, p1, p1, p2});
        plans.push_back({p0, p0, p2, p2, p1});
        plans.push_back({p0, p0, p0, p1, p2});
    }
    if (k >= 4) {
        int8_t p0 = (int8_t)scored[0].second, p1 = (int8_t)scored[1].second;
        int8_t p2 = (int8_t)scored[2].second, p3 = (int8_t)scored[3].second;
        plans.push_back({p0, p0, p1, p2, p3});
    }
    if (k >= 5) {
        plans.push_back({(int8_t)scored[0].second, (int8_t)scored[1].second, (int8_t)scored[2].second, (int8_t)scored[3].second, (int8_t)scored[4].second});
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
    for (int i = 0; i < 5; ++i)
        if (assigns[i] >= 0 && assigns[i] < N) ++extra[assigns[i]];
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
        if (val > best_val) { best_val = val; best_sp = (int8_t)p; }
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
            int deg = (int)adj[p].size();
            if (u + extra[p] >= 5 && (deg >= 5 || !(u >= 5 && extra[p] >= 3)))
                hubs.push_back({deg, (int8_t)p});
        }
        sort(hubs.rbegin(), hubs.rend());
        for (int i = 0; i < min((int)hubs.size(), max_sp); ++i)
            moves.push_back(Move{pl, hubs[i].second});
    }
    return moves;
}

// ---------- fast greedy policy (used for opponent model and rollouts) ----------
static Move policy_move(const State& s, bool for_me, int tl) {
    const uint8_t* um = for_me ? s.my_u.data() : s.opp_u.data();
    const uint8_t* ut = for_me ? s.my_t.data() : s.opp_t.data();
    const uint8_t* uo = for_me ? s.opp_u.data() : s.my_u.data();

    int8_t c[MAXN];
    for (int p = 0; p < N; ++p) c[p] = um[p] > uo[p] ? 1 : (uo[p] > um[p] ? -1 : 0);

    int mn[MAXN], on[MAXN], cand[MAXN], nc = 0;
    for (int p = 0; p < N; ++p) {
        int a = 0, b = 0;
        for (int nb : adj[p]) { if (c[nb] == 1) ++a; else if (c[nb] == -1) ++b; }
        mn[p] = a; on[p] = b;
        if (ut[p] > 0 && (um[p] > 0 || a > 0)) cand[nc++] = p;
    }

    Move m;
    for (int i = 0; i < 5; ++i) m.a[i] = -1;
    int added[MAXN] = {0};
    bool touched[MAXN] = {false};

    for (int i = 0; i < 5; ++i) {
        int rem = 5 - i;
        double bestv = -1e18;
        int bp = -1;
        for (int k = 0; k < nc; ++k) {
            int p = cand[k];
            int a = um[p] + added[p];
            int d0 = a - (int)uo[p];
            int deg = (int)adj[p].size();
            double g;
            if (d0 <= 0) {
                int need = -d0 + 1 + (tl == 1 && on[p] > mn[p] ? 1 : 0);
                double F = 18.0 + deg * 1.5 + (on[p] > mn[p] ? 6.0 : 0.0);
                if (need <= rem) g = F / need;
                else g = 3.0 / need;
            } else {
                if (tl > 4 && deg >= 6 && a < 5 && (5 - a) <= rem) g = 2.0;
                else if (d0 <= 1 && on[p] > 0 && on[p] >= mn[p]) g = 7.0;
                else if (d0 >= 3) g = -14.0;
                else if (d0 == 2) g = -3.0;
                else g = 1.0;
            }
            if (tl > 2 && deg >= 6 && a < 5 && (5 - a) <= rem) g += (deg - 5) * 6.0;
            else if (tl > 2 && deg >= 5 && a < 5) g += (deg - 4) * 2.5;
            if (tl > 3) g += hub_reach[p] * 0.4 + bridge_bonus[p] * 0.5;
            if (!touched[p] && tl > 3) g -= 12.0 + (ut[p] <= 1 ? 5.0 : 0.0);
            else if (!touched[p] && tl > 2) g -= 3.0 + (ut[p] <= 1 ? 5.0 : 0.0);
            g += deg * 0.05;
            if (g > bestv) { bestv = g; bp = p; }
        }
        if (bp < 0) break;
        m.a[i] = (int8_t)bp;
        ++added[bp];
        touched[bp] = true;
    }
    m.spread = pick_best_spread(s, m.a, for_me, tl);
    return m;
}

static double rollout(const State& st, const Move& m, const Move& o, int depth, int tl, TP deadline, bool& timed_out) {
    State s = st;
    step_state(s, m, o);
    --tl;
    for (int k = 0; k < depth && tl > 0; ++k) {
        if ((k & 1) == 1 && chrono::steady_clock::now() > deadline) {
            timed_out = true;
            return eval_state(s, tl);
        }
        Move a = policy_move(s, true, tl);
        Move b = policy_move(s, false, tl);
        step_state(s, a, b);
        --tl;
    }
    return eval_state(s, tl);
}

struct DuctNode {
    State st;
    int tl = 0;
    int visits = 0;
    vector<Move> my_m, opp_m;
    vector<double> my_w, opp_w;
    vector<int> my_n, opp_n;
    vector<double> my_prior, opp_prior;
    vector<int> children; // flattened my_m.size() * opp_m.size(), -1 if unexpanded
};

static bool same_move_d(const Move& x, const Move& y) {
    if (x.spread != y.spread) return false;
    auto xa = x.a, ya = y.a;
    sort(xa.begin(), xa.end());
    sort(ya.begin(), ya.end());
    return xa == ya;
}

static void build_candidates(const State& s, int tl, int max_my, int max_opp,
                             vector<Move>& mc, vector<double>& mp,
                             vector<Move>& oc, vector<double>& op) {
    Move opol = policy_move(s, false, tl);
    Move mpol = policy_move(s, true, tl);

    vector<Move> mm = gen_full_moves(s, true, tl, 7, 2);
    mm.push_back(mpol);
    { Move nosp = mpol; nosp.spread = -1; mm.push_back(nosp); }
    vector<Move> forced_waves;
    if (tl > 4) {
        vector<pair<int, int>> rhubs;
        for (int p = 0; p < N; ++p) {
            if (s.my_t[p] == 0) continue;
            bool reach = (s.my_u[p] > 0);
            if (!reach) for (int nb : adj[p]) if (s.my_u[nb] > s.opp_u[nb]) { reach = true; break; }
            if (reach && (int)adj[p].size() >= 4) rhubs.push_back({(int)adj[p].size(), p});
        }
        sort(rhubs.rbegin(), rhubs.rend());
        for (int i = 0; i < min((int)rhubs.size(), 3); ++i) {
            int p = rhubs[i].second;
            Move wm; for (int k = 0; k < 5; ++k) wm.a[k] = (int8_t)p; wm.spread = (int8_t)p;
            forced_waves.push_back(wm);
        }
    }
    vector<Move> uniq_mm;
    for (const auto& m : mm) {
        bool dup = false;
        for (const auto& u : uniq_mm) if (same_move_d(m, u)) { dup = true; break; }
        if (!dup) uniq_mm.push_back(m);
    }
    vector<pair<double, int>> sc;
    for (int i = 0; i < (int)uniq_mm.size(); ++i) {
        State t = s;
        step_state(t, uniq_mm[i], opol);
        sc.push_back({eval_state(t, tl - 1), i});
    }
    sort(sc.begin(), sc.end(), [](auto& a, auto& b) { return a.first > b.first; });
    mc.clear(); mp.clear();
    for (const auto& fw : forced_waves) {
        bool dup = false;
        for (const auto& u : mc) if (same_move_d(fw, u)) { dup = true; break; }
        if (!dup) { mc.push_back(fw); mp.push_back(0.5); }
    }
    double best_s = sc.empty() ? 0.0 : sc[0].first;
    for (int i = 0; i < (int)sc.size() && (int)mc.size() < max_my; ++i) {
        const auto& m = uniq_mm[sc[i].second];
        bool dup = false;
        for (const auto& u : mc) if (same_move_d(m, u)) { dup = true; break; }
        if (!dup) {
            mc.push_back(m);
            mp.push_back(0.5 + 0.3 * tanh((sc[i].first - best_s) / 100.0));
        }
    }

    vector<Move> om = gen_full_moves(s, false, tl, 6, 2);
    om.push_back(opol);
    vector<Move> uniq_om;
    for (const auto& m : om) {
        bool dup = false;
        for (const auto& u : uniq_om) if (same_move_d(m, u)) { dup = true; break; }
        if (!dup) uniq_om.push_back(m);
    }
    vector<pair<double, int>> osc;
    for (int j = 0; j < (int)uniq_om.size(); ++j) {
        State t = s;
        step_state(t, mpol, uniq_om[j]);
        osc.push_back({eval_state(t, tl - 1), j});
    }
    sort(osc.begin(), osc.end(), [](auto& a, auto& b) { return a.first < b.first; });
    oc.clear(); op.clear();
    oc.push_back(opol); op.push_back(0.65);
    double best_o = osc.empty() ? 0.0 : osc[0].first;
    for (int i = 0; i < (int)osc.size() && (int)oc.size() < max_opp; ++i) {
        const auto& m = uniq_om[osc[i].second];
        bool dup = false;
        for (const auto& u : oc) if (same_move_d(m, u)) { dup = true; break; }
        if (!dup) {
            oc.push_back(m);
            op.push_back(0.5 + 0.3 * tanh((best_o - osc[i].first) / 100.0));
        }
    }
}

Move choose_move(const State& root, int tl, TP deadline) {
    vector<DuctNode> pool;
    pool.reserve(512);
    {
        DuctNode rn;
        rn.st = root;
        rn.tl = tl;
        build_candidates(root, tl, 18, 10, rn.my_m, rn.my_prior, rn.opp_m, rn.opp_prior);
        rn.my_w.assign(rn.my_m.size(), 0.0);
        rn.my_n.assign(rn.my_m.size(), 0);
        rn.opp_w.assign(rn.opp_m.size(), 0.0);
        rn.opp_n.assign(rn.opp_m.size(), 0);
        rn.children.assign(rn.my_m.size() * rn.opp_m.size(), -1);
        pool.push_back(std::move(rn));
    }

    if (pool[0].my_m.empty()) return policy_move(root, true, tl);
    if (pool[0].my_m.size() == 1) return pool[0].my_m[0];

    double root_eval = eval_state(root, tl);
    double scale = max(120.0, (tl <= 4 ? 260.0 : 140.0));
    auto norm_eval = [&](double val) -> double {
        if (val > 5e8) return 1.0;
        if (val < -5e8) return 0.0;
        return 0.5 + 0.5 * tanh((val - root_eval) / scale);
    };

    const double C_UCT = 0.45;
    const double P_WT = 0.25;
    int iters = 0;

    while (chrono::steady_clock::now() < deadline) {
        if ((iters & 7) == 7 && chrono::steady_clock::now() >= deadline) break;
        ++iters;

        vector<pair<int, pair<int, int>>> path;
        int cur = 0;
        while (true) {
            DuctNode& nd = pool[cur];
            double logN = log((double)max(1, nd.visits) + 1.0);
            int bi = 0;
            double bsc = -1e18;
            for (int i = 0; i < (int)nd.my_m.size(); ++i) {
                double q = (nd.my_n[i] > 0) ? (nd.my_w[i] / nd.my_n[i]) : nd.my_prior[i];
                double u = C_UCT * sqrt(logN / (nd.my_n[i] + 1.0));
                double pb = P_WT * nd.my_prior[i] / (nd.my_n[i] + 1.0);
                if (q + u + pb > bsc) { bsc = q + u + pb; bi = i; }
            }
            int bj = 0;
            bsc = -1e18;
            for (int j = 0; j < (int)nd.opp_m.size(); ++j) {
                double q = (nd.opp_n[j] > 0) ? (nd.opp_w[j] / nd.opp_n[j]) : nd.opp_prior[j];
                double u = C_UCT * sqrt(logN / (nd.opp_n[j] + 1.0));
                double pb = P_WT * nd.opp_prior[j] / (nd.opp_n[j] + 1.0);
                if (q + u + pb > bsc) { bsc = q + u + pb; bj = j; }
            }
            path.push_back({cur, {bi, bj}});
            int cidx = bi * (int)nd.opp_m.size() + bj;
            int child = nd.children[cidx];
            if (child >= 0) {
                cur = child;
                if (pool[cur].tl <= 0 || pool[cur].my_m.empty()) break;
                continue;
            }
            // Leaf reached
            State leaf_st = nd.st;
            step_state(leaf_st, nd.my_m[bi], nd.opp_m[bj]);
            int rem_tl = nd.tl - 1;

            // Expand if parent has enough visits and pool has space
            if (rem_tl > 0 && nd.visits >= 4 && pool.size() < 450 && path.size() < 4) {
                DuctNode ch;
                ch.st = leaf_st;
                ch.tl = rem_tl;
                build_candidates(leaf_st, rem_tl, 10, 6, ch.my_m, ch.my_prior, ch.opp_m, ch.opp_prior);
                ch.my_w.assign(ch.my_m.size(), 0.0);
                ch.my_n.assign(ch.my_m.size(), 0);
                ch.opp_w.assign(ch.opp_m.size(), 0.0);
                ch.opp_n.assign(ch.opp_m.size(), 0);
                ch.children.assign(ch.my_m.size() * ch.opp_m.size(), -1);
                int new_id = (int)pool.size();
                pool.push_back(std::move(ch));
                pool[cur].children[cidx] = new_id;
            }

            // Rollout from leaf_st for up to 4 turns
            int r_steps = min(rem_tl, 4);
            for (int k = 0; k < r_steps; ++k) {
                if (chrono::steady_clock::now() >= deadline) break;
                Move a = policy_move(leaf_st, true, rem_tl);
                Move b = policy_move(leaf_st, false, rem_tl);
                step_state(leaf_st, a, b);
                --rem_tl;
            }
            double v = norm_eval(eval_state(leaf_st, rem_tl));
            for (const auto& step : path) {
                DuctNode& pnd = pool[step.first];
                int mi = step.second.first;
                int oj = step.second.second;
                ++pnd.visits;
                ++pnd.my_n[mi];
                pnd.my_w[mi] += v;
                ++pnd.opp_n[oj];
                pnd.opp_w[oj] += (1.0 - v);
            }
            break;
        }
    }

    const DuctNode& rn = pool[0];
    int max_n = 0;
    for (int n : rn.my_n) max_n = max(max_n, n);
    int bestIdx = 0;
    double bestVal = -1e18;
    for (int i = 0; i < (int)rn.my_m.size(); ++i) {
        if (rn.my_n[i] == 0 || rn.my_n[i] * 3 < max_n) continue;
        double mean = rn.my_w[i] / rn.my_n[i];
        if (mean > bestVal) { bestVal = mean; bestIdx = i; }
    }
    return rn.my_m[bestIdx];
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
        double bh = 0.0;
        for (int nb : adj[p]) {
            int d1 = (int)adj[nb].size();
            s2 += d1;
            if (d1 >= 6) bh = max(bh, (d1 - 5) * 6.0);
            for (int nb2 : adj[nb]) {
                int d2 = (int)adj[nb2].size();
                if (d2 >= 6) bh = max(bh, (d2 - 5) * 3.0);
            }
        }
        deg2[p] = s2;
        hub_reach[p] = bh;
    }

    auto compute_bridges = [&](int my_s, int opp_s) {
        if (my_s < 0 || opp_s < 0) return;
        auto bfs = [&](int src) {
            vector<int> d(N, 999), q = {src};
            d[src] = 0;
            for (size_t i = 0; i < q.size(); ++i) {
                for (int nb : adj[q[i]]) if (d[nb] > d[q[i]] + 1) { d[nb] = d[q[i]] + 1; q.push_back(nb); }
            }
            return d;
        };
        auto dm = bfs(my_s), dop = bfs(opp_s);
        int sp = dm[opp_s];
        for (int p = 0; p < N; ++p) {
            bridge_bonus[p] = (dm[p] + dop[p] <= sp + 2 && abs(dm[p] - dop[p]) <= 2) ? 6.0 : 0.0;
        }
    };

    int turn = 0;
    while (true) {
        State s;
        int mu, mt, ou, ot, ca;
        if (!(cin >> mu >> mt >> ou >> ot >> ca)) break;
        auto start = chrono::steady_clock::now();
        auto deadline = start + chrono::milliseconds(turn == 0 ? 750 : 30);

        int my_s = -1, opp_s = -1;
        s.my_u[0] = (uint8_t)mu; s.my_t[0] = (uint8_t)mt;
        s.opp_u[0] = (uint8_t)ou; s.opp_t[0] = (uint8_t)ot;
        if (mu > 0) my_s = 0;
        if (ou > 0) opp_s = 0;
        for (int i = 1; i < N; ++i) {
            cin >> mu >> mt >> ou >> ot >> ca;
            s.my_u[i] = (uint8_t)mu; s.my_t[i] = (uint8_t)mt;
            s.opp_u[i] = (uint8_t)ou; s.opp_t[i] = (uint8_t)ot;
            if (mu > 0) my_s = i;
            if (ou > 0) opp_s = i;
        }
        if (turn == 0) compute_bridges(my_s, opp_s);

        Move m = choose_move(s, N - turn, deadline);
        for (int i = 0; i < 5; ++i) cout << (int)max<int8_t>(m.a[i], 0) << '\n';
        if (m.spread < 0) cout << "NONE\n";
        else cout << (int)m.spread << '\n';
        cout.flush();
        ++turn;
    }
    return 0;
}
