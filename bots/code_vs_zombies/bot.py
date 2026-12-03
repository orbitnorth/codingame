import math
import sys
import time

FIB = [1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987, 1597, 2584]


def fib_mult(k: int) -> int:
    if k < len(FIB):
        return FIB[k]
    a, b = FIB[-2], FIB[-1]
    for _ in range(len(FIB), k + 1):
        a, b = b, a + b
    return b


def dist2(x1: int, y1: int, x2: int, y2: int) -> int:
    dx = x1 - x2
    dy = y1 - y2
    return dx * dx + dy * dy


def move_towards(x: int, y: int, tx: int, ty: int, speed: int) -> tuple[int, int]:
    dx = tx - x
    dy = ty - y
    d2 = dx * dx + dy * dy
    if d2 <= speed * speed:
        return tx, ty
    d = math.sqrt(d2)
    return int(x + dx * speed / d), int(y + dy * speed / d)


def simulate_turn(
    ash_x: int,
    ash_y: int,
    humans: list[tuple[int, int]],
    zombies: list[tuple[int, int]],
    tx: int,
    ty: int,
) -> tuple[int, int, list[tuple[int, int]], list[tuple[int, int]], int]:
    # 1. Zombies move 400 towards closest human (including Ash)
    next_zombies: list[tuple[int, int]] = []
    for zx, zy in zombies:
        best_x, best_y = ash_x, ash_y
        best_d2 = dist2(zx, zy, ash_x, ash_y)
        for hx, hy in humans:
            d2 = dist2(zx, zy, hx, hy)
            if d2 < best_d2:
                best_d2 = d2
                best_x, best_y = hx, hy
        next_zombies.append(move_towards(zx, zy, best_x, best_y, 400))

    # 2. Ash moves 1000 towards target
    nx, ny = move_towards(ash_x, ash_y, tx, ty, 1000)

    # 3. Zombies within 2000 of Ash are destroyed
    alive_zombies: list[tuple[int, int]] = []
    killed = 0
    for zx, zy in next_zombies:
        if dist2(nx, ny, zx, zy) <= 4_000_000:
            killed += 1
        else:
            alive_zombies.append((zx, zy))

    base_worth = len(humans) * len(humans) * 10
    turn_score = sum(base_worth * fib_mult(i) for i in range(killed))

    # 4. Zombies eat any human they share coordinates with
    z_set = set(alive_zombies)
    alive_humans = [(hx, hy) for (hx, hy) in humans if (hx, hy) not in z_set]

    return nx, ny, alive_humans, alive_zombies, turn_score


def greedy_target(
    ash_x: int,
    ash_y: int,
    humans: list[tuple[int, int]],
    zombies: list[tuple[int, int]],
) -> tuple[int, int]:
    if not humans or not zombies:
        return ash_x, ash_y

    # Find savable humans and their urgency slack
    best_urgent = None
    best_slack = 10**9
    best_dist = 10**9

    for hx, hy in humans:
        min_zd = 10**9
        nearest_z = zombies[0]
        for zx, zy in zombies:
            d = math.hypot(zx - hx, zy - hy)
            if d < min_zd:
                min_zd = d
                nearest_z = (zx, zy)

        z_turns = math.ceil(min_zd / 400.0) if min_zd > 0 else 0
        # Ash only needs to get within 2000 of the zombie/human
        ash_d = math.hypot(ash_x - hx, ash_y - hy)
        ash_turns = max(0, math.ceil((ash_d - 2000.0) / 1000.0))

        if ash_turns <= z_turns:
            slack = z_turns - ash_turns
            if slack < best_slack or (slack == best_slack and ash_d < best_dist):
                best_slack = slack
                best_dist = ash_d
                best_urgent = nearest_z

    if best_urgent is not None and best_slack <= 2:
        return best_urgent

    # If humans are safe, move towards zombie centroid to group/kill combos
    cx = sum(zx for zx, _ in zombies) // len(zombies)
    cy = sum(zy for zy, _ in zombies) // len(zombies)
    if best_urgent is not None:
        # Blend towards centroid while staying close enough to savable human
        return cx, cy
    return zombies[0]


def rollout_score(
    ash_x: int,
    ash_y: int,
    humans: list[tuple[int, int]],
    zombies: list[tuple[int, int]],
    first_tx: int,
    first_ty: int,
    max_turns: int = 80,
) -> int:
    total = 0
    ax, ay = ash_x, ash_y
    hs = humans
    zs = zombies
    tx, ty = first_tx, first_ty

    for turn in range(max_turns):
        ax, ay, hs, zs, pts = simulate_turn(ax, ay, hs, zs, tx, ty)
        if not hs:
            return 0
        total += pts
        if not zs:
            return total
        tx, ty = greedy_target(ax, ay, hs, zs)

    return total


def choose_target(
    ash_x: int,
    ash_y: int,
    humans: list[tuple[int, int]],
    zombies: list[tuple[int, int]],
    zombies_next: list[tuple[int, int]],
) -> tuple[int, int]:
    start = time.perf_counter()
    deadline = start + 0.055  # 55ms budget (100ms limit)

    candidates: list[tuple[int, int]] = []
    seen = set()

    def add_cand(tx: int, ty: int) -> None:
        tx = max(0, min(15999, int(tx)))
        ty = max(0, min(8999, int(ty)))
        if (tx, ty) not in seen:
            seen.add((tx, ty))
            candidates.append((tx, ty))

    # 1. Greedy policy choice
    gx, gy = greedy_target(ash_x, ash_y, humans, zombies)
    add_cand(gx, gy)

    # 2. Stay put
    add_cand(ash_x, ash_y)

    # 3. Zombie centroid
    cx = sum(zx for zx, _ in zombies_next) // len(zombies_next)
    cy = sum(zy for zy, _ in zombies_next) // len(zombies_next)
    add_cand(cx, cy)

    # 4. Most threatened savable humans & their attackers
    human_threats = []
    for hx, hy in humans:
        min_zd = min(math.hypot(zx - hx, zy - hy) for zx, zy in zombies)
        ash_d = math.hypot(ash_x - hx, ash_y - hy)
        z_turns = math.ceil(min_zd / 400.0) if min_zd > 0 else 0
        ash_turns = max(0, math.ceil((ash_d - 2000.0) / 1000.0))
        if ash_turns <= z_turns:
            human_threats.append((z_turns - ash_turns, hx, hy))
    human_threats.sort()
    for _, hx, hy in human_threats[:5]:
        add_cand(hx, hy)

    # 5. Nearest zombies (next pos)
    z_sorted = sorted(
        zombies_next, key=lambda z: dist2(ash_x, ash_y, z[0], z[1])
    )
    for zx, zy in z_sorted[:6]:
        add_cand(zx, zy)

    best_target = candidates[0]
    best_score = -1

    for tx, ty in candidates:
        if time.perf_counter() > deadline:
            break
        score = rollout_score(ash_x, ash_y, humans, zombies, tx, ty)
        if score > best_score:
            best_score = score
            best_target = (tx, ty)

    return best_target


def main() -> None:
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        ash_x, ash_y = map(int, line.split())
        human_count = int(sys.stdin.readline())
        humans: list[tuple[int, int]] = []
        for _ in range(human_count):
            _, hx, hy = map(int, sys.stdin.readline().split())
            humans.append((hx, hy))

        zombie_count = int(sys.stdin.readline())
        zombies: list[tuple[int, int]] = []
        zombies_next: list[tuple[int, int]] = []
        for _ in range(zombie_count):
            _, zx, zy, znx, zny = map(int, sys.stdin.readline().split())
            zombies.append((zx, zy))
            zombies_next.append((znx, zny))

        tx, ty = choose_target(ash_x, ash_y, humans, zombies, zombies_next)
        print(f"{tx} {ty}", flush=True)


if __name__ == "__main__":
    main()
