"""Interpolation Methods, written by hand (see docs/adr/0001-hand-written-interpolation.md).

Each Method takes Readings sorted by time and a Target Time (minutes since midnight)
and returns (estimate_watts, readings_used). No input checking happens here: the
caller (core.estimate) guarantees the Target Time lies inside the Data Range.
"""


def linear(readings, target_minutes):
    """Linear interpolation between the two Readings that bracket the Target Time.

    With bracketing Readings (t0, P0) and (t1, P1), where t0 <= t <= t1:

        P(t) = P0 + (P1 - P0) * (t - t0) / (t1 - t0)

    i.e. start at P0 and walk along the straight line joining the two Readings.
    """
    # Find the first pair of neighbouring Readings with t0 <= target <= t1.
    for left, right in zip(readings, readings[1:]):
        if left.minutes <= target_minutes <= right.minutes:
            t0, p0 = left.minutes, left.watts
            t1, p1 = right.minutes, right.watts
            slope = (p1 - p0) / (t1 - t0)  # watts per minute
            estimate = p0 + slope * (target_minutes - t0)
            return estimate, [left, right]
    raise ValueError("Target Time is not between any two Readings.")


def nearest_readings(readings, target_minutes, points):
    """Pick the Readings Lagrange will use: the `points` Readings nearest the Target Time.

    This is a sliding window: we always take the closest Readings, whichever side of
    the Target Time they are on. When two Readings are equally far away, the earlier
    one wins, so the choice is always the same for the same Dataset.

    points: an int (2-6) or "all". If the Dataset has fewer Readings than asked for,
    all of them are used (core.estimate warns about this).
    Returns the chosen Readings in time order.
    """
    if points == "all" or points >= len(readings):
        return list(readings)
    # Sort key: (distance from the Target Time, time). The second part breaks
    # distance ties in favour of the earlier Reading.
    by_distance = sorted(
        readings,
        key=lambda reading: (abs(reading.minutes - target_minutes), reading.minutes),
    )
    chosen = by_distance[:points]
    chosen.sort(key=lambda reading: reading.minutes)  # back into time order
    return chosen


def lagrange(readings, target_minutes, points):
    """Lagrange interpolation through the `points` Readings nearest the Target Time.

    With chosen Readings (x_0, y_0) ... (x_{n-1}, y_{n-1}) and Target Time x:

        L_i(x) = product over every j != i of (x - x_j) / (x_i - x_j)

        P(x)   = y_0 * L_0(x) + y_1 * L_1(x) + ... + y_{n-1} * L_{n-1}(x)

    Each basis polynomial L_i is 1 at its own Reading's time and 0 at every other
    chosen Reading's time, so P passes through all the chosen Readings.

    Times are kept in minutes since midnight, the same unit as the rest of the core.
    (Each L_i is a ratio of time differences, so minutes or hours give the same answer.)
    The result may be negative; core.estimate clamps it and warns.
    """
    used = nearest_readings(readings, target_minutes, points)
    return lagrange_value(used, target_minutes), used


def lagrange_value(used, x):
    """Evaluate the Lagrange polynomial through the Readings `used` at time x (minutes).

    P(x) = sum of y_i * L_i(x), with L_i(x) = product over j != i of (x - x_j) / (x_i - x_j).
    Shared by lagrange() and the plot's curve (curve.py), so both use the same math.
    The value is raw: it may be negative.
    """
    value = 0.0
    for i, reading_i in enumerate(used):
        x_i, y_i = reading_i.minutes, reading_i.watts

        # Build the basis polynomial L_i(x) one factor at a time.
        basis = 1.0
        for j, reading_j in enumerate(used):
            if j == i:
                continue
            x_j = reading_j.minutes
            basis *= (x - x_j) / (x_i - x_j)

        value += y_i * basis

    return value
