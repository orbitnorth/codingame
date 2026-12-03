#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <vector>
#ifdef _MSC_VER
#include <intrin.h>
#endif

using namespace std;
using TP = chrono::steady_clock::time_point;

static constexpr int MAXN = 90;

static inline int popcnt64(uint64_t x) {
#ifdef _MSC_VER
    return (int)__popcnt64(x);
#else
    return __builtin_popcountll(x);
#endif
}

struct Bit90 {
    uint64_t lo = 0, hi = 0;
    inline void set(int i) {
        if (i < 64) lo |= (1ULL << i);
        else hi |= (1ULL << (i - 64));
    }
    inline bool has(int i) const {
        return (i < 64) ? ((lo >> i) & 1ULL) : ((hi >> (i - 64)) & 1ULL);
    }
    inline bool any_and(const Bit90& o) const {
        return ((lo & o.lo) | (hi & o.hi)) != 0;
    }
    inline int popcnt_and(const Bit90& o) const {
        return popcnt64(lo & o.lo) + popcnt64(hi & o.hi);
    }
};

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
array<Bit90, MAXN> adj_mask{};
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
    Bit90 m_mask, o_mask;
    for (int p = 0; p < N; ++p) {
        my_tot += s.my_u[p];
        opp_tot += s.opp_u[p];
        if (s.my_u[p] > s.opp_u[p]) { c[p] = 1; ++my_ctrl; m_mask.set(p); }
        else if (s.opp_u[p] > s.my_u[p]) { c[p] = -1; ++opp_ctrl; o_mask.set(p); }
    }
    if (my_ctrl == N) return 1e9 + turns_left * 1000.0;
    if (my_tot == 0) return -1e9;
    if (opp_tot == 0) return 1e9 + turns_left * 1000.0;

    if (turns_left <= 0) {
        return (my_ctrl - opp_ctrl) * 10000.0 + (my_tot - opp_tot) * 0.1;
    }

    double ctrl_w = (turns_left <= 4) ? 260.0 : (turns_left <= 10 ? 120.0 : 65.0);
    double unit_w = (turns_left <= 2) ? 1.0 : (turns_left <= 8 ? 10.0 : 14.0);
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
        int vor = 0, my_reach = 0, opp_reach = 0, my_cut = 0, opp_cut = 0;
        for (int p = 0; p < N; ++p) {
            if (dm[p] < do_[p]) ++vor;
            else if (do_[p] < dm[p]) --vor;
            if (dm[p] < 999 && do_[p] == 999 && c[p] != 1) ++my_cut;
            if (do_[p] < 999 && dm[p] == 999 && c[p] != -1) ++opp_cut;
            if (dm[p] <= 1 && s.my_t[p] > 0) ++my_reach;
            if (do_[p] <= 1 && s.opp_t[p] > 0) ++opp_reach;
        }
        score += vor * 3.5 + (my_reach - opp_reach) * 2.5 + (my_cut - opp_cut) * 8.0;

        // 2-pass local influence diffusion
        double inf1[MAXN], inf2[MAXN];
        for (int p = 0; p < N; ++p) {
            int d = (int)s.my_u[p] - (int)s.opp_u[p];
            if (d > 8) d = 8; else if (d < -8) d = -8;
            inf1[p] = (double)d;
        }
        for (int p = 0; p < N; ++p) {
            double sum = 0.0;
            for (int nb : adj[p]) sum += inf1[nb];
            inf2[p] = 0.6 * inf1[p] + (adj[p].empty() ? 0.0 : 0.4 * sum / adj[p].size());
        }
        double diff_score = 0.0;
        for (int p = 0; p < N; ++p) {
            if (c[p] == 1 && inf2[p] < -0.5) diff_score -= 3.0;
            else if (c[p] != 1 && inf2[p] > 0.8) diff_score += 2.5;
        }
        score += diff_score;
    }

    for (int p = 0; p < N; ++p) {
        int deg = (int)adj[p].size();
        int mn = m_mask.popcnt_and(adj_mask[p]);
        int on = o_mask.popcnt_and(adj_mask[p]);
        if (c[p] == 1) {
            if (on > mn) score -= (s.my_u[p] - s.opp_u[p] == 1) ? 45.0 : 16.0;
            else if (mn > on) score += 14.0;
            else score += 5.0;
            if (on > 0 && (int)s.my_u[p] - (int)s.opp_u[p] >= 2) score += 4.5;
            if (turns_left > 3) score += deg * 1.8 + deg2[p] * 0.25 + hub_reach[p] * 0.7 + bridge_bonus[p];
            int excess = (int)s.my_u[p] - (int)s.opp_u[p] - 1;
            if (excess > 2 && on == 0 && (deg < 5 || turns_left <= 2)) score -= excess * 5.0;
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
    Bit90 m_ctrl, o_ctrl;
    for (int p = 0; p < N; ++p) {
        if (s.my_u[p] > s.opp_u[p]) m_ctrl.set(p);
        else if (s.opp_u[p] > s.my_u[p]) o_ctrl.set(p);
    }
    array<bool, MAXN> my_valid{}, opp_valid{};
    for (int p = 0; p < N; ++p) {
        if (s.my_t[p] > 0 && (s.my_u[p] > 0 || m_ctrl.any_and(adj_mask[p]))) my_valid[p] = true;
        if (s.opp_t[p] > 0 && (s.opp_u[p] > 0 || o_ctrl.any_and(adj_mask[p]))) opp_valid[p] = true;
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
        else if (diff >= -2 && diff < 0) val += 38.0 / (-diff + 1);
        else if (diff >= -5 && diff <= -3) val += (deg >= 6 && turns_left > 5 ? 30.0 : 18.0) / (-diff + 1);
        else if (diff == 1 && on >= mn) val += 34.0;
        if (deg >= 5 && u_me < 5 && turns_left > 3) val += (deg - 4) * 5.0;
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
        plans.push_back({p0, p1, p1, p2, p3});
        plans.push_back({p0, p1, p2, p2, p3});
    }
    if (k >= 5) {
        int8_t p0 = (int8_t)scored[0].second, p1 = (int8_t)scored[1].second;
        int8_t p2 = (int8_t)scored[2].second, p3 = (int8_t)scored[3].second, p4 = (int8_t)scored[4].second;
        plans.push_back({p0, p1, p2, p3, p4});
        plans.push_back({p0, p0, p1, p2, p4});
        plans.push_back({p0, p0, p0, p1, p4});
        plans.push_back({p0, p0, p0, p4, p4});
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
                if (d0 <= -3 && !(deg >= 6 && tl > 5)) F *= 0.6;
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

Move choose_move(const State& root, int tl, TP deadline) {
    Move opol = policy_move(root, false, tl);
    Move mpol = policy_move(root, true, tl);

    // ---- my candidates, pruned at 1-ply vs predicted opponent ----
    vector<Move> mm = gen_full_moves(root, true, tl, 8, 3);
    mm.push_back(mpol);
    {
        Move nosp = mpol; nosp.spread = -1;
        mm.push_back(nosp);
    }
    auto build_greedy_move = [&](bool for_me, const Move& vs_m) -> vector<Move> {
        vector<pair<double, int>> rscored;
        for (int p = 0; p < N; ++p) {
            int tol = for_me ? root.my_t[p] : root.opp_t[p];
            if (tol == 0) continue;
            int u = for_me ? root.my_u[p] : root.opp_u[p];
            int uo = for_me ? root.opp_u[p] : root.my_u[p];
            bool ok = (u > 0);
            if (!ok) for (int nb : adj[p]) {
                int nu = for_me ? root.my_u[nb] : root.opp_u[nb];
                int nou = for_me ? root.opp_u[nb] : root.my_u[nb];
                if (nu > nou) { ok = true; break; }
            }
            if (ok) {
                int diff = u - uo;
                double sc_r = (int)adj[p].size() * 2.0 + (diff == 0 ? 12.0 : (diff < 0 && diff >= -2 ? 8.0 : 0.0)) + (diff == 1 ? 6.0 : 0.0);
                rscored.push_back({sc_r, p});
            }
        }
        sort(rscored.rbegin(), rscored.rend());
        vector<int> reach;
        for (int i = 0; i < (int)rscored.size() && i < 12; ++i) reach.push_back(rscored[i].second);
        vector<Move> out;
        if (reach.empty() || chrono::steady_clock::now() > deadline) return out;
        Move gm;
        for (int k = 0; k < 5; ++k) gm.a[k] = (int8_t)reach[0];
        gm.spread = -1;
        for (int slot = 0; slot < 5; ++slot) {
            if (chrono::steady_clock::now() > deadline) break;
            double bv = for_me ? -1e18 : 1e18;
            int bp = reach[0];
            for (int p : reach) {
                gm.a[slot] = (int8_t)p;
                for (int s2 = slot + 1; s2 < 5; ++s2) gm.a[s2] = (int8_t)p;
                State t = root;
                if (for_me) step_state(t, gm, vs_m);
                else step_state(t, vs_m, gm);
                double v = eval_state(t, tl - 1);
                if (for_me ? (v > bv) : (v < bv)) { bv = v; bp = p; }
            }
            gm.a[slot] = (int8_t)bp;
        }
        // 1-swap coordinate refinement
        for (int slot = 0; slot < 5; ++slot) {
            if (chrono::steady_clock::now() > deadline) break;
            int orig = gm.a[slot];
            double bv = for_me ? -1e18 : 1e18;
            int bp = orig;
            for (int p : reach) {
                gm.a[slot] = (int8_t)p;
                State t = root;
                if (for_me) step_state(t, gm, vs_m);
                else step_state(t, vs_m, gm);
                double v = eval_state(t, tl - 1);
                if (for_me ? (v > bv) : (v < bv)) { bv = v; bp = p; }
            }
            gm.a[slot] = (int8_t)bp;
        }
        out.push_back(gm);
        int extra[MAXN] = {0};
        for (int k = 0; k < 5; ++k) ++extra[gm.a[k]];
        for (int p = 0; p < N; ++p) {
            int u = (for_me ? root.my_u[p] : root.opp_u[p]) + extra[p];
            if (u >= 5 && (int)adj[p].size() >= 4) {
                Move gsp = gm; gsp.spread = (int8_t)p;
                out.push_back(gsp);
            }
        }
        return out;
    };

    auto gms = build_greedy_move(true, opol);
    for (const auto& m : gms) mm.push_back(m);
    auto ogms = build_greedy_move(false, mpol);
    if (!ogms.empty()) {
        auto gms2 = build_greedy_move(true, ogms[0]);
        for (const auto& m : gms2) mm.push_back(m);
    }
    vector<Move> forced_waves;
    if (tl > 4) {
        vector<pair<int, int>> rhubs;
        for (int p = 0; p < N; ++p) {
            if (root.my_t[p] == 0) continue;
            bool reach = (root.my_u[p] > 0);
            if (!reach) {
                for (int nb : adj[p]) if (root.my_u[nb] > root.opp_u[nb]) { reach = true; break; }
            }
            if (reach && (int)adj[p].size() >= 4) rhubs.push_back({(int)adj[p].size(), p});
        }
        sort(rhubs.rbegin(), rhubs.rend());
        for (int i = 0; i < min((int)rhubs.size(), 4); ++i) {
            int p = rhubs[i].second;
            Move wm;
            for (int k = 0; k < 5; ++k) wm.a[k] = (int8_t)p;
            wm.spread = (int8_t)p;
            forced_waves.push_back(wm);
        }
    }
    auto same_move = [](const Move& x, const Move& y) {
        if (x.spread != y.spread) return false;
        auto xa = x.a, ya = y.a;
        sort(xa.begin(), xa.end());
        sort(ya.begin(), ya.end());
        return xa == ya;
    };
    vector<Move> uniq_mm;
    for (const auto& m : mm) {
        bool dup = false;
        for (const auto& u : uniq_mm) if (same_move(m, u)) { dup = true; break; }
        if (!dup) uniq_mm.push_back(m);
    }
    vector<pair<double, int>> sc;
    for (int i = 0; i < (int)uniq_mm.size(); ++i) {
        State t = root;
        step_state(t, uniq_mm[i], opol);
        sc.push_back({eval_state(t, tl - 1), i});
    }
    sort(sc.begin(), sc.end(), [](auto& a, auto& b) { return a.first > b.first; });
    vector<Move> mc = forced_waves;
    for (int i = 0; i < (int)sc.size() && (int)mc.size() < 72; ++i) {
        const auto& m = uniq_mm[sc[i].second];
        bool dup = false;
        for (const auto& u : mc) if (same_move(m, u)) { dup = true; break; }
        if (!dup) mc.push_back(m);
    }

    // ---- opponent candidates: policy + most dangerous replies ----
    vector<Move> om = gen_full_moves(root, false, tl, 6, 2);
    for (const auto& m : ogms) om.push_back(m);
    vector<pair<double, int>> osc;
    for (int j = 0; j < (int)om.size(); ++j) {
        State t = root;
        step_state(t, mpol, om[j]);
        osc.push_back({eval_state(t, tl - 1), j});
    }
    sort(osc.begin(), osc.end(), [](auto& a, auto& b) { return a.first < b.first; });
    vector<Move> oc;
    vector<double> ow;
    oc.push_back(opol); ow.push_back(2.0);
    for (int i = 0; i < (int)osc.size() && i < 9; ++i) {
        oc.push_back(om[osc[i].second]);
        ow.push_back(1.0);
    }

    vector<vector<State>> sim(mc.size(), vector<State>(oc.size(), root));
    vector<int> alive(mc.size());
    iota(alive.begin(), alive.end(), 0);
    int bestIdx = 0;

    vector<int> last_ids;
    vector<vector<double>> last_mat;
    vector<double> last_scores;

    const int depths[] = {0, 1, 2, 3, 5, 7};
    int cur_d = -1;
    for (int d : depths) {
        if (d >= tl || (d > 5 && tl > 8)) break;
        vector<pair<double, int>> res;
        vector<vector<double>> cur_mat(alive.size(), vector<double>(oc.size(), 0.0));
        bool ok = true;
        int steps_needed = (cur_d < 0) ? 1 : (d - cur_d);
        for (size_t ai = 0; ai < alive.size(); ++ai) {
            int idx = alive[ai];
            double mean = 0, sw = 0, mnv = 1e30;
            for (size_t j = 0; j < oc.size(); ++j) {
                if (chrono::steady_clock::now() > deadline) { ok = false; break; }
                State& st = sim[idx][j];
                if (cur_d < 0) {
                    step_state(st, mc[idx], oc[j]);
                } else {
                    int sim_tl = tl - 1 - cur_d;
                    for (int s_i = 0; s_i < steps_needed && sim_tl > 0; ++s_i) {
                        if (chrono::steady_clock::now() > deadline) { ok = false; break; }
                        Move a = policy_move(st, true, sim_tl);
                        Move b = policy_move(st, false, sim_tl);
                        step_state(st, a, b);
                        --sim_tl;
                    }
                    if (!ok) break;
                }
                double v = eval_state(st, max(0, tl - 1 - d));
                cur_mat[ai][j] = v;
                mean += ow[j] * v; sw += ow[j];
                mnv = min(mnv, v);
            }
            if (!ok) break;
            res.push_back({0.7 * mean / sw + 0.3 * mnv, (int)ai});
        }
        if (!ok) break;
        cur_d = d;
        last_ids = alive;
        last_mat = std::move(cur_mat);
        last_scores.assign(alive.size(), 0.0);
        for (const auto& r : res) last_scores[r.second] = r.first;

        sort(res.begin(), res.end(), [](auto& a, auto& b) { return a.first > b.first; });
        bestIdx = alive[res[0].second];
        size_t keep = max<size_t>(5, (res.size() * 6) / 10);
        if (keep > res.size()) keep = res.size();
        vector<int> next_alive;
        next_alive.reserve(keep);
        for (size_t i = 0; i < keep; ++i) next_alive.push_back(alive[res[i].second]);
        alive = std::move(next_alive);
    }

    // Payoff-Matrix Regret Matching over final completed depth
    int K = (int)last_ids.size(), O = (int)oc.size();
    if (K >= 2 && O >= 2) {
        double vmin = 1e30, vmax = -1e30;
        for (int i = 0; i < K; ++i)
            for (int j = 0; j < O; ++j) {
                vmin = min(vmin, last_mat[i][j]);
                vmax = max(vmax, last_mat[i][j]);
            }
        double span = max(1.0, vmax - vmin);
        vector<double> reg_m(K, 0.0), reg_o(O, 0.0), avg_m(K, 0.0), p(K, 1.0 / K), q(O, 1.0 / O);
        const int ITERS = 128;
        for (int it = 0; it < ITERS; ++it) {
            double sm = 0.0, so = 0.0;
            for (int i = 0; i < K; ++i) sm += max(0.0, reg_m[i]);
            for (int i = 0; i < K; ++i) p[i] = (sm > 1e-12) ? (max(0.0, reg_m[i]) / sm) : (1.0 / K);
            for (int j = 0; j < O; ++j) so += max(0.0, reg_o[j]);
            for (int j = 0; j < O; ++j) q[j] = (so > 1e-12) ? (max(0.0, reg_o[j]) / so) : (1.0 / O);

            double ev = 0.0;
            vector<double> um(K, 0.0), uo(O, 0.0);
            for (int i = 0; i < K; ++i) {
                for (int j = 0; j < O; ++j) {
                    double mij = (last_mat[i][j] - vmin) / span;
                    um[i] += mij * q[j];
                    uo[j] -= mij * p[i];
                }
                ev += p[i] * um[i];
                avg_m[i] += p[i];
            }
            for (int i = 0; i < K; ++i) reg_m[i] += um[i] - ev;
            for (int j = 0; j < O; ++j) reg_o[j] += uo[j] + ev;
        }
        double smin = *min_element(last_scores.begin(), last_scores.end());
        double smax = *max_element(last_scores.begin(), last_scores.end());
        double sspan = max(1.0, smax - smin);
        double best_comb = -1e18;
        for (int i = 0; i < K; ++i) {
            double eq = avg_m[i] / ITERS;
            double rob = (last_scores[i] - smin) / sspan;
            double comb = 0.35 * eq + 0.65 * rob;
            if (comb > best_comb) { best_comb = comb; bestIdx = last_ids[i]; }
        }
    }
    return mc[bestIdx];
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
        adj_mask[u].set(v);
        adj_mask[v].set(u);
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
