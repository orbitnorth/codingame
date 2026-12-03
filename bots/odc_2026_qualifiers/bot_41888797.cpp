#include <algorithm>
#include <array>
#include <chrono>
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

struct Pol { double flip, touch, hub; };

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
        if (s.my_u[p] > s.opp_u[p]) { c[p] = 1; ++my_ctrl; }
        else if (s.opp_u[p] > s.my_u[p]) { c[p] = -1; ++opp_ctrl; }
    }
    if (my_ctrl == N) return 1e9 + turns_left * 1000.0;
    if (my_tot == 0) return -1e9;
    if (opp_tot == 0) return 1e9 + turns_left * 1000.0;
    if (turns_left <= 0) return (my_ctrl - opp_ctrl) * 10000.0 + (my_tot - opp_tot) * 0.1;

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
            if (on > mn) score -= (s.my_u[p] == 1) ? 42.0 : 16.0;
            else if (mn > on) score += 14.0;
            else score += 5.0;
            if (turns_left > 3) score += deg * 1.8 + deg2[p] * 0.25;
            int excess = (int)s.my_u[p] - (int)s.opp_u[p] - 1;
            if (excess > 2 && on == 0 && (deg < 5 || turns_left <= 2)) score -= excess * 2.5;
        } else if (c[p] == -1) {
            if (mn > on) score += (s.opp_u[p] == 1) ? 35.0 : 14.0;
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
            if (u + extra[p] >= 5 && !(u >= 5 && extra[p] >= 3))
                hubs.push_back({(int)adj[p].size(), (int8_t)p});
        }
        sort(hubs.rbegin(), hubs.rend());
        for (int i = 0; i < min((int)hubs.size(), max_sp); ++i)
            moves.push_back(Move{pl, hubs[i].second});
    }
    return moves;
}

// ---------- parameterised greedy policy ----------
static const Pol VARIANTS[4] = {
    {18.0, 3.0, 2.5},   // default
    {18.0, 0.5, 2.5},   // sprinkler
    {18.0, 7.0, 2.5},   // concentrator
    {18.0, 3.0, 5.0},   // hub rusher
};
static constexpr int NV = 4;

static Move policy_move(const State& s, bool for_me, int tl, const Pol& P) {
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
                int need = -d0 + 1;
                double F = P.flip + deg * 1.5 + (on[p] > mn[p] ? 6.0 : 0.0);
                g = (need <= rem) ? F / need : 3.0 / need;
            } else {
                if (d0 <= 1 && on[p] > 0 && on[p] >= mn[p]) g = 5.0;
                else if (d0 >= 3) g = -14.0;
                else if (d0 == 2) g = -3.0;
                else g = 1.0;
            }
            if (tl > 2 && deg >= 5 && a < 5) g += (deg - 4) * P.hub;
            if (!touched[p] && tl > 2) g -= P.touch + (ut[p] <= 1 ? 5.0 : 0.0);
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

static double rollout(const State& st, const Move& m, const Move& o, int depth, int tl,
                      const Pol& pm, const Pol& po) {
    State s = st;
    step_state(s, m, o);
    --tl;
    for (int k = 0; k < depth && tl > 0; ++k) {
        Move a = policy_move(s, true, tl, pm);
        Move b = policy_move(s, false, tl, po);
        step_state(s, a, b);
        --tl;
    }
    return eval_state(s, tl);
}

// ---------- opponent identification ----------
static double verr[NV] = {0, 0.5, 0.5, 0.5};
static State prevS;
static Move prevMy;
static int prevTl = 0;
static bool havePrev = false;

static void update_opp_model(const State& cur) {
    if (!havePrev) return;
    for (int v = 0; v < NV; ++v) {
        Move o = policy_move(prevS, false, prevTl, VARIANTS[v]);
        State t = prevS;
        step_state(t, prevMy, o);
        int e = 0;
        for (int p = 0; p < N; ++p) e += abs((int)t.opp_u[p] - (int)cur.opp_u[p]);
        verr[v] = verr[v] * 0.7 + e;
    }
}

static int best_variant() {
    int b = 0;
    for (int v = 1; v < NV; ++v) if (verr[v] < verr[b] - 1e-9) b = v;
    return b;
}

Move choose_move(const State& root, int tl, TP deadline) {
    int bv = best_variant();
    const Pol& polMe = VARIANTS[0];
    const Pol& polOpp = VARIANTS[bv];

    Move opol = policy_move(root, false, tl, polOpp);
    Move mpol = policy_move(root, true, tl, polMe);

    // ---- my candidates ----
    vector<Move> mm = gen_full_moves(root, true, tl, 8, 3);
    mm.push_back(mpol);
    { Move nosp = mpol; nosp.spread = -1; mm.push_back(nosp); }
    vector<pair<double, int>> sc;
    for (int i = 0; i < (int)mm.size(); ++i) {
        State t = root;
        step_state(t, mm[i], opol);
        sc.push_back({eval_state(t, tl - 1), i});
    }
    sort(sc.begin(), sc.end(), [](auto& a, auto& b) { return a.first > b.first; });
    vector<Move> mc;
    for (int i = 0; i < (int)sc.size() && i < 40; ++i) mc.push_back(mm[sc[i].second]);

    // ---- opponent candidates ----
    vector<Move> oc;
    vector<double> ow;
    oc.push_back(opol); ow.push_back(2.5);
    for (int v = 0; v < NV; ++v) {
        if (v == bv) continue;
        Move o = policy_move(root, false, tl, VARIANTS[v]);
        bool dup = false;
        for (auto& x : oc) if (x.a == o.a && x.spread == o.spread) { dup = true; break; }
        if (!dup) { oc.push_back(o); ow.push_back(0.7); }
    }
    {
        vector<Move> om = gen_full_moves(root, false, tl, 6, 2);
        vector<pair<double, int>> osc;
        for (int j = 0; j < (int)om.size(); ++j) {
            State t = root;
            step_state(t, mpol, om[j]);
            osc.push_back({eval_state(t, tl - 1), j});
        }
        sort(osc.begin(), osc.end(), [](auto& a, auto& b) { return a.first < b.first; });
        for (int i = 0; i < (int)osc.size() && i < 4; ++i) {
            oc.push_back(om[osc[i].second]);
            ow.push_back(0.7);
        }
    }

    vector<int> alive(mc.size());
    iota(alive.begin(), alive.end(), 0);
    int bestIdx = 0;

    const int depths[] = {0, 1, 2, 3, 5, 7, 10, 14};
    for (int d : depths) {
        if (d >= tl) break;
        vector<pair<double, int>> res;
        bool ok = true;
        for (int idx : alive) {
            double mean = 0, sw = 0, mnv = 1e30;
            for (size_t j = 0; j < oc.size(); ++j) {
                if (chrono::steady_clock::now() > deadline) { ok = false; break; }
                double v = rollout(root, mc[idx], oc[j], d, tl, polMe, polOpp);
                mean += ow[j] * v; sw += ow[j];
                mnv = min(mnv, v);
            }
            if (!ok) break;
            res.push_back({0.7 * mean / sw + 0.3 * mnv, idx});
        }
        if (!ok) break;
        sort(res.begin(), res.end(), [](auto& a, auto& b) { return a.first > b.first; });
        bestIdx = res[0].second;
        size_t keep = max<size_t>(5, (res.size() * 6) / 10);
        if (keep > res.size()) keep = res.size();
        alive.clear();
        for (size_t i = 0; i < keep; ++i) alive.push_back(res[i].second);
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
    }
    for (int p = 0; p < N; ++p) {
        int s2 = 0;
        for (int nb : adj[p]) s2 += (int)adj[nb].size();
        deg2[p] = s2;
    }

    int turn = 0;
    while (true) {
        State s;
        int mu, Analyzed bot_v5.cpp:L1-520

Here is the updated, copy-paste-ready prompt with our **latest C++17 bot (`bot_v5.cpp`)**, all **live benchmark results**, and **key strategic insights** so far:

```markdown
I am competing in CodinGame "ODC Champions 2026 Qualifications" (Bot Programming, 1v1 on an undirected graph, 50ms per turn, 1000ms turn 1). Write a significantly stronger single-file C++17 bot to beat Top-3 / Rank #1 bots.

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

## Key Insights & Current Status
1. **Unit Factories (`deg >= 6`):** Spreading from a planet with `deg >= 6` creates `deg - 5` net free units per turn with 0 tolerance cost. `deg == 5` is unit-neutral while expanding to 5 neighbors.
2. **Tolerance Discipline:** Concentrated splits (`5`, `4+1`, `3+2`, `3+1+1`, `2+2+1`, `2+1+1+1`) preserve tolerance and win contested hubs; avoid 5x1-unit sprinkles in early/mid game.
3. **Attrition Cascades:** Flipping one central bridge node can flip `opp_nbrs > my_nbrs` across multiple neighbors at once.
4. **What Top-3 Bots Do (from live logs of `Insomniacc`, `Pikathu`, `Opus`):**
   - On Turns 1–3, they aggressively spread from their starting planet / high-degree hubs to flood reachability, while concentrating 3–5 units onto central bridge hubs (`2+1+1+1`, `3+1+1`, `3+2`, `5`).
   - Our live submission `41888234` (Iterative-Deepening Successive-Halving Rollout) reached **Rank #46 / 276** (`31.63` TrueSkill, tied/beat Rank #3 `Pikathu` 20–20).
   - Our latest local upgrade `bot_v5.cpp` beat `41888234` **22–18 (55%)** in local self-play and beat **Rank #5 `Sinclair_MBS` 18–10**, but still lost **13–23** to **Rank #2 `A_6564`** and **0–35** to **Rank #1 `Insomniacc`**.
5. **Where `bot_v5.cpp` Still Weakens vs Rank #1:**
   - Rollout `policy_move` and `gen_full_moves` still miss some multi-turn spread chains and `2+1+1+1` / `3+1+1` midgame captures on large graphs (`N = 50..90`).
   - Opponent modeling in `oc` only uses `gen_full_moves(..., 6, 2)` and `policy_move`—if the opponent plays an unexpected spread or blitzes a bridge, our 1-ply pre-filter (`mc` top 36) may have already pruned the best counter.
   - `eval_state` can be improved with better endgame exactness (`turns_left <= 4`), articulation/cut-vertex awareness, or faster bitboard/MCTS/DUCT/RHEA search.

## Current Best C++17 Bot (`bot_v5.cpp`)
Improve the search, opponent modeling, and evaluation within 40ms/turn (850ms turn 1):

```cpp
#include <algorithm>
#include <array>
#include <chrono>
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
        array<int16_t, MAXN> dm{}, do_{};
        dm.fill(999); do_.fill(999);
        array<int, MAXN> qm{}, qo{};
        int hm = 0, tm = 0, ho = 0, to = 0;
        for (int p = 0; p < N; ++p) {
            if (c[p] == 1) { dm[p] = 0; qm[tm++] = p; }
            else if (c[p] == -1) { do_[p] = 0; qo[to++] = p; }
        }
        while (hm < tm) {
            int u = qm[hm++];
            for (int nb : adj[u]) if (dm[nb] > dm[u] + 1) { dm[nb] = dm[u] + 1; qm[tm++] = nb; }
        }
        while (ho < to) {
            int u = qo[ho++];
            for (int nb : adj[u]) if (do_[nb] > do_[u] + 1) { do_[nb] = do_[u] + 1; qo[to++] = nb; }
        }
        int vor = 0;
        for (int p = 0; p < N; ++p) {
            if (dm[p] < do_[p]) ++vor;
            else if (do_[p] < dm[p]) --vor;
        }
        score += vor * 3.0;
    }

    for (int p = 0; p < N; ++p) {
        int deg = (int)adj[p].size();
        int mn = 0, on = 0;
        for (int nb : adj[p]) {
            if (c[nb] == 1) ++mn;
            else if (c[nb] == -1) ++on;
        }
        if (c[p] == 1) {
            if (on > mn) score -= (s.my_u[p] == 1) ? 42.0 : 16.0;
            else if (mn > on) score += 14.0;
            else score += 5.0;
            if (on > 0 && (int)s.my_u[p] - (int)s.opp_u[p] >= 2) score += 4.5;
            if (turns_left > 3) score += deg * 1.8 + deg2[p] * 0.25 + hub_reach[p] * 0.7 + bridge_bonus[p];
            int excess = (int)s.my_u[p] - (int)s.opp_u[p] - 1;
            if (excess > 2 && on == 0 && (deg < 5 || turns_left <= 2)) score -= excess * 2.5;
        } else if (c[p] == -1) {
            if (mn > on) score += (s.opp_u[p] == 1) ? 35.0 : 14.0;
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
        val = deg * 3.5 + deg2[p] * 0.35 + hub_reach[p] * 1.1 + bridge_bonus[p] * 1.2 + leverage * 6.0;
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
                int need = -d0 + 1;
                double F = 18.0 + deg * 1.5 + (on[p] > mn[p] ? 6.0 : 0.0) + (on[p] == 0 ? 5.0 : 0.0);
                if (need <= rem) g = F / need;
                else g = 3.0 / need;
            } else {
                if (d0 <= 1 && on[p] > 0 && on[p] >= mn[p]) g = 7.0;
                else if (d0 >= 3) g = -14.0;
                else if (d0 == 2) g = -3.0;
                else g = 1.0;
            }
            if (tl > 2 && deg >= 6 && a < 5 && (5 - a) <= rem) g += (deg - 5) * 6.0;
            else if (tl > 2 && deg >= 5 && a < 5) g += (deg - 4) * 2.5;
            if (tl > 3) g += hub_reach[p] * 0.4 + bridge_bonus[p] * 0.5;
            if (!touched[p] && tl > 2) g -= 3.0 + (ut[p] <= 1 ? 5.0 : 0.0);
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

static double rollout(const State& st, const Move& m, const Move& o, int depth, int tl) {
    State s = st;
    step_state(s, m, o);
    --tl;
    for (int k = 0; k < depth && tl > 0; ++k) {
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

    vector<Move> mm = gen_full_moves(root, true, tl, 8, 3);
    mm.push_back(mpol);
    {
        Move nosp = mpol; nosp.spread = -1;
        mm.push_back(nosp);
    }
    vector<pair<double, int>> sc;
    for (int i = 0; i < (int)mm.size(); ++i) {
        State t = root;
        step_state(t, mm[i], opol);
        sc.push_back({eval_state(t, tl - 1), i});
    }
    sort(sc.begin(), sc.end(), [](auto& a, auto& b) { return a.first > b.first; });
    vector<Move> mc;
    for (int i = 0; i < (int)sc.size() && i < 36; ++i) mc.push_back(mm[sc[i].second]);

    vector<Move> om = gen_full_moves(root, false, tl, 6, 2);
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
    for (int i = 0; i < (int)osc.size() && i < 5; ++i) {
        oc.push_back(om[osc[i].second]);
        ow.push_back(1.0);
    }

    vector<int> alive(mc.size());
    iota(alive.begin(), alive.end(), 0);
    int bestIdx = 0;

    const int depths[] = {0, 1, 2, 3, 5, 7, 10};
    for (int d : depths) {
        if (d >= tl) break;
        vector<pair<double, int>> res;
        bool ok = true;
        for (int idx : alive) {
            double mean = 0, sw = 0, mnv = 1e30;
            for (size_t j = 0; j < oc.size(); ++j) {
                if (chrono::steady_clock::now() > deadline) { ok = false; break; }
                double v = rollout(root, mc[idx], oc[j], d, tl);
                mean += ow[j] * v; sw += ow[j];
                mnv = min(mnv, v);
            }
            if (!ok) break;
            res.push_back({0.7 * mean / sw + 0.3 * mnv, idx});
        }
        if (!ok) break;
        sort(res.begin(), res.end(), [](auto& a, auto& b) { return a.first > b.first; });
        bestIdx = res[0].second;
        size_t keep = max<size_t>(5, (res.size() * 6) / 10);
        if (keep > res.size()) keep = res.size();
        alive.clear();
        for (size_t i = 0; i < keep; ++i) alive.push_back(res[i].second);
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
        auto deadline = start + chrono::milliseconds(turn == 0 ? 850 : 40);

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
```

Return a complete, self-contained, single-file C++17 solution (no external libraries) and briefly explain the key algorithmic improvements you made.
```mt, ou, ot, ca;
        if (!(cin >> mu >> mt >> ou >> ot >> ca)) break;
        auto start = chrono::steady_clock::now();
        auto deadline = start + chrono::milliseconds(turn == 0 ? 850 : 40);

        s.my_u[0] = (uint8_t)mu; s.my_t[0] = (uint8_t)mt;
        s.opp_u[0] = (uint8_t)ou; s.opp_t[0] = (uint8_t)ot;
        for (int i = 1; i < N; ++i) {
            cin >> mu >> mt >> ou >> ot >> ca;
            s.my_u[i] = (uint8_t)mu; s.my_t[i] = (uint8_t)mt;
            s.opp_u[i] = (uint8_t)ou; s.opp_t[i] = (uint8_t)ot;
        }

        update_opp_model(s);

        int tl = N - turn;
        Move m = choose_move(s, tl, deadline);
        for (int i = 0; i < 5; ++i) if (m.a[i] < 0) m.a[i] = 0;
        for (int i = 0; i < 5; ++i) cout << (int)m.a[i] << '\n';
        if (m.spread < 0) cout << "NONE\n";
        else cout << (int)m.spread << '\n';
        cout.flush();

        prevS = s; prevMy = m; prevTl = tl; havePrev = true;
        ++turn;
    }
    return 0;
}
