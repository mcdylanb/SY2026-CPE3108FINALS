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
