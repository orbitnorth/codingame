# C++17 Single-File Optimization Challenge Template

Use this template for **ODC Stage 3 Semi-Final (3h Optimization Challenge)** and CodinGame Optimization puzzles where high iteration counts (LAHC, Tabu Search, LNS, Chokudai, RHEA, or Turn-1 full-plan precomputation) directly improve your score.

> **Single-File Submission Warning:** CodinGame submissions are **single-file**. **Never** `#include "cpp_advanced_algorithms.hpp"` in a submitted file—copy-paste only the needed `namespace cg` structs/functions inline. Also, because this template defines a global `DeadlineGuard` (matching `cpp_bot_template.md`), **do not** write `using namespace cg;` at file scope when pasting from `cpp_advanced_algorithms.hpp`; qualify `cg::DeadlineGuard` (or remove the duplicate global `DeadlineGuard`).

## Compile & Usage Flags

- **CodinGame submission language:** `C++` (runs with `-O2`/`-O3` C++17+ on the platform; do **not** pass `-DLOCAL_BENCH` or `-DLOCAL_DEBUG`).
- **GCC / Clang local benchmark build (`opt_bench.py`, release speed + `BENCH_SCORE` output):**
  ```bash
  g++ -std=c++17 -O2 -Wall -Wextra -DNDEBUG -DLOCAL_BENCH opt.cpp -o opt
  ```
- **MSVC (Windows) local benchmark build:**
  ```bat
  cl /nologo /std:c++17 /EHsc /O2 /W4 /DNDEBUG /DLOCAL_BENCH opt.cpp /Fe:opt.exe
  ```
- **Local debug build (both `DBG(...)` and `BENCH_SCORE` enabled):**
  ```bash
  g++ -std=c++17 -O2 -Wall -Wextra -DLOCAL_DEBUG -DLOCAL_BENCH opt.cpp -o opt
  ```
- **Benchmark across multiple local test cases with `opt_bench.py`:**
  ```bash
  python -B knowledge_base/tools/opt_bench.py --cmd ./opt --cases cases/*.txt --objective maximize
  ```

---

## Self-Contained C++17 Template (`opt.cpp`)

Uses **standard C++17 headers only** (`<algorithm>`, `<array>`, `<chrono>`, `<cmath>`, `<cstdint>`, `<iostream>`, `<string>`, `<vector>`) — portable across GCC, Clang, and MSVC with zero warnings under `-Wall -Wextra` and `/W4`.

```cpp
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <string>
#include <vector>

constexpr bool MULTI_TURN = false;       // false = one-shot static optimization; true = multi-turn loop
constexpr int64_t TOTAL_BUDGET_MS = 850; // safe margin for 1000 ms one-shot (adjust for 5s/10s limits)
constexpr int64_t FIRST_TURN_MS = 850;   // safe margin for 1000 ms Turn 1 (multi-turn)
constexpr int64_t TURN_MS = 40;          // safe margin for 50 ms Turn >= 2 (multi-turn)

#ifdef LOCAL_DEBUG
constexpr bool ENABLE_DBG = true;
#else
constexpr bool ENABLE_DBG = false;
#endif

#define DBG(expr)                              \
    do {                                       \
        if (ENABLE_DBG) {                      \
            std::cerr << expr << '\n';         \
        }                                      \
    } while (false)

inline void emit_local_score(double score) {
#ifdef LOCAL_BENCH
    std::cerr << "BENCH_SCORE: " << score << '\n';
#else
    (void)score;
#endif
}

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

struct ProblemState {
    std::string raw_first_line;
    bool has_input = false;
};

struct TurnInput {
    int turn_idx = 0;
    std::string first_token;
};

bool read_init(ProblemState& state) {
    // One-shot: read the full problem instance here.
    // Multi-turn: read only static header/map lines before the turn loop.
    if (!std::getline(std::cin, state.raw_first_line)) {
        state.has_input = false;
        return false;
    }
    state.has_input = true;
    return true;
}

bool read_turn(const ProblemState& state, TurnInput& turn) {
    (void)state;
    if (!(std::cin >> turn.first_token)) {
        return false;
    }
    // Consume the remaining per-turn entities/lines here before deciding.
    return true;
}

std::vector<std::string> solve_one_shot(const ProblemState& state,
                                        const DeadlineGuard& guard) {
    (void)state;

    // Fallback-first: construct a 100%-legal constructive solution before metaheuristics.
    std::vector<std::string> best_lines = {"WAIT"};
    double best_score = 0.0;

    uint64_t iters = 0;
    while (!guard.check(iters)) {
        // Anytime improvement step (LAHC / Tabu / LNS / Chokudai) here.
        ++iters;
        if (iters >= 1) {
            break;  // remove once real anytime optimization loop is implemented
        }
    }

    DBG("one_shot elapsed_ms=" << guard.elapsed_ms() << " score=" << best_score);
    emit_local_score(best_score);
    return best_lines;
}

std::string decide_turn_action(const ProblemState& state,
                               const TurnInput& turn,
                               const DeadlineGuard& guard) {
    (void)state;
    (void)turn;

    std::string best_action = "WAIT";
    double best_score = 0.0;

    uint64_t iters = 0;
    while (!guard.check(iters)) {
        // Anytime Turn-1 precomputation or per-turn rollout / RHEA / LNS step here.
        ++iters;
        if (iters >= 1) {
            break;  // remove once real anytime optimization loop is implemented
        }
    }

    emit_local_score(best_score);
    return best_action;
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);

    ProblemState state;
    if (!MULTI_TURN) {
        read_init(state);  // tolerate empty stdin cleanly
        DeadlineGuard guard(TOTAL_BUDGET_MS);
        const std::vector<std::string> out_lines = solve_one_shot(state, guard);
        for (const std::string& line : out_lines) {
            std::cout << line << '\n';
        }
        std::cout.flush();
        return 0;
    }

    if (!read_init(state)) {
        return 0;
    }

    TurnInput turn;
    int turn_idx = 0;
    while (read_turn(state, turn)) {
        turn.turn_idx = turn_idx;
        const int64_t budget_ms = (turn_idx == 0) ? FIRST_TURN_MS : TURN_MS;
        DeadlineGuard guard(budget_ms);

        const std::string action = decide_turn_action(state, turn, guard);
        DBG("turn=" << turn_idx << " elapsed_ms=" << guard.elapsed_ms() << " act=" << action);

        std::cout << action << '\n';
        std::cout.flush();
        ++turn_idx;
    }

    return 0;
}
```
