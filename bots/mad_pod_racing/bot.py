import sys


def main():
    boost_used = False
    prev_x = None
    prev_y = None

    while True:
        line1 = sys.stdin.readline()
        if not line1:
            break
        x, y, next_cp_x, next_cp_y, next_cp_dist, next_cp_angle = map(int, line1.split())
        line2 = sys.stdin.readline()
        if not line2:
            break
        _opp_x, _opp_y = map(int, line2.split())

        if prev_x is None:
            vx, vy = 0, 0
        else:
            vx = x - prev_x
            vy = y - prev_y
        prev_x, prev_y = x, y

        # Compensate for inertia/drift when aiming
        target_x = int(next_cp_x - 3 * vx)
        target_y = int(next_cp_y - 3 * vy)

        abs_angle = abs(next_cp_angle)
        if not boost_used and abs_angle < 10 and next_cp_dist > 4500:
            thrust = "BOOST"
            boost_used = True
        elif abs_angle > 90:
            thrust = "0"
        elif abs_angle > 45:
            thrust = str(max(20, int(100 * (1 - (abs_angle - 45) / 60))))
        else:
            thrust = "100"

        print(f"{target_x} {target_y} {thrust}", flush=True)


if __name__ == "__main__":
    main()
