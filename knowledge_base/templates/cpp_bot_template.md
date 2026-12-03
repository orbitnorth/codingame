# C++17 Single-File Contest Bot Template

Use this template when raw simulation throughput (`50,000+` rollouts in `40 ms`), bitboard alpha-beta search, or heavy continuous physics gives C++17 a decisive edge over Python. See [`README.md`](README.md) for the Python vs C++17 decision matrix and [`../concepts/02_simulation_speed_and_time_budget.md`](../concepts/02_simulation_speed_and_time_budget.md) for optimization patterns.

## Compile & Usage Flags

- **CodinGame submission language:** `C++` (runs with `-O2`/`-O3` C++17+ on the platform).
- **Local debug build (with `DBG(...)` enabled):**
  ```bash
  g++ -std=c++17 -O2 -Wall -Wextra -DLOCAL_DEBUG bot.cpp -o bot
  ```
- **Local release/benchmark build (zero `stderr` overhead):**
  ```bash
  g++ -std=c++17 -O3 -march=native -DNDEBUG bot.cpp -o bot
  ```
- **Benchmark with `local_arena.py`:**
  ```bash
  python -B knowledge_base/tools/local_arena.py bench --cmd ./bot --input turn_fixture.txt --mode step
  ```

---

## Self-Contained C++17 Template (`bot.cpp`)

Uses **standard C++17 headers only** (`<iostream>`, `<vector>`, `<string>`, `<chrono>`, `<algorithm>`, `<cstdint>`, `<cmath>`, `<array>`) — portable across GCC, Clang, and MSVC.

```cpp
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <string>
#include <vector>

constexpr int64_t FIRST_TURN_MS = 850;  // safe margin for 1000 ms Turn 1
constexpr int64_t TURN_MS = 40;         // safe margin for 50 ms per-turn games

#ifdef LOCAL_DEBUG
constexpr bool ENABLE_DBG = true;
#else
constexpr bool ENABLE_DBG = false;
#endif

#define DBG(expr)                                      \
    do {                                               \
        if (ENABLE_DBG) {                              \
            std::cerr << expr << '\n';                 \
        }                                              \
    } while (false)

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

struct GameState {
    int width = 0;
    int height = 0;
    int my_id = 0;
};

struct TurnInput {
    int turn_idx = 0;
    std::string first_token;
};

bool read_init(GameState& state) {
    // Example:
    // if (!(std::cin >> state.width >> state.height >> state.my_id)) return false;
    (void)state;
    return true;
}

bool read_turn(const GameState& state, TurnInput& turn) {
    (void)state;
    // Read the first token/field of the turn; return false cleanly on EOF.
    if (!(std::cin >> turn.first_token)) {
        return false;
    }
    // Consume the remaining per-turn entities/lines here before deciding.
    return true;
}

std::string decide_action(const GameState& state,
                          const TurnInput& turn,
                          const DeadlineGuard& guard) {
    (void)state;
    (void)turn;

    // Fallback-first: maintain a valid legal action before entering search.
    std::string best_action = "WAIT";

    uint64_t iters = 0;
    while (true) {
        if ((iters & 63) == 0 && guard.expired()) {
            break;
        }
        // Perform search / rollout / iterative deepening step here.
        ++iters;
        if (iters >= 1) {
            break;  // remove once real search loop is implemented
        }
    }

    return best_action;
}

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);

    GameState state;
    if (!read_init(state)) {
        return 0;
    }

    TurnInput turn;
    int turn_idx = 0;
    while (read_turn(state, turn)) {
        turn.turn_idx = turn_idx;
        const int64_t budget_ms = (turn_idx == 0) ? FIRST_TURN_MS : TURN_MS;
        DeadlineGuard guard(budget_ms);

        const std::string action = decide_action(state, turn, guard);
        DBG("turn=" << turn_idx << " elapsed_ms=" << guard.elapsed_ms() << " act=" << action);

        std::cout << action << '\n';
        std::cout.flush();
        ++turn_idx;
    }

    return 0;
}
```
