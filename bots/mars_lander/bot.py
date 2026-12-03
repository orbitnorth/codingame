import math
import sys


def clamp(val: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, val))


def main() -> None:
    n = int(sys.stdin.readline())
    surface = [tuple(map(int, sys.stdin.readline().split())) for _ in range(n)]

    flat_x1 = 0
    flat_x2 = 6999
    flat_y = 0
    for i in range(n - 1):
        x1, y1 = surface[i]
        x2, y2 = surface[i + 1]
        if y1 == y2 and x2 - x1 >= 1000:
            flat_x1, flat_x2, flat_y = x1, x2, y1
            break

    target_x = (flat_x1 + flat_x2) // 2

    while True:
        line = sys.stdin.readline()
        if not line:
            break
        x, y, hs, vs, fuel, rotate, power = map(int, line.split())

        # Highest terrain between current X and landing zone
        lo_x = min(x, flat_x1)
        hi_x = max(x, flat_x2)
        max_obs_y = flat_y
        for sx, sy in surface:
            if lo_x <= sx <= hi_x and sy > max_obs_y:
                max_obs_y = sy

        in_zone = (flat_x1 + 120) <= x <= (flat_x2 - 120)
        alt = y - flat_y

        # Horizontal control
        if not in_zone:
            dx = target_x - x
            # Desired horizontal speed towards flat zone center
            dist = abs(dx)
            if dist > 2000:
                speed_cap = 45.0
            elif dist > 1000:
                speed_cap = 35.0
            else:
                speed_cap = 22.0
            desired_hs = math.copysign(min(speed_cap, dist * 0.035), dx)

            # If we need to clear a high ridge, limit tilt so we don't lose altitude
            max_tilt = 22 if y < max_obs_y + 300 else 45
            # Positive rotate accelerates LEFT (-hs), negative accelerates RIGHT (+hs)
            desired_rot = clamp(round((hs - desired_hs) * 1.1), -max_tilt, max_tilt)
        else:
            # Inside landing zone: kill horizontal speed and straighten up before touchdown
            turns_to_straight = math.ceil(abs(rotate) / 15.0)
            est_alt_needed = max(90, turns_to_straight * max(25, -vs) + 45)
            if alt <= est_alt_needed or abs(hs) <= 10:
                desired_rot = 0
            else:
                desired_rot = clamp(round(hs * 1.4), -30, 30)

        # Vertical / thrust control
        if not in_zone:
            if y < max_obs_y + 200 and vs < 6:
                desired_power = 4
            elif y < max_obs_y + 400 and vs < 0:
                desired_power = 4
            elif vs <= -15:
                desired_power = 4
            elif abs(desired_rot) > 20 and vs < -5:
                desired_power = 4
            elif vs <= -8 and y < max_obs_y + 700:
                desired_power = 3
            else:
                desired_power = 0
        elif abs(desired_rot) > 20:
            # Tilted: need strong thrust to keep vertical component near gravity
            desired_power = 4 if vs < -10 else 3
        else:
            if vs <= -35:
                desired_power = 4
            elif vs <= -25:
                desired_power = 3
            elif vs <= -16 and alt < 500:
                desired_power = 2
            elif alt < 120 and vs < -10:
                desired_power = 3
            else:
                desired_power = 0

        print(f"{desired_rot} {desired_power}", flush=True)


if __name__ == "__main__":
    main()
