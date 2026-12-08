"""The curve the Method actually used for one Estimate, as (minutes, watts) points.

This is what the plot draws through the Readings Used:

    Linear   -> the straight segment between its two Readings Used
    Lagrange -> the polynomial through the Readings Used, drawn only across their
                span (for Points = All that span is the whole Data Range)

Values are raw (never clamped), so a Lagrange swing below 0 W stays visible.
The math is the same hand-written math the Methods use (see methods.py and
docs/adr/0001-hand-written-interpolation.md).

This module must not import tkinter or matplotlib.
"""

from . import methods


def curve_points(result, samples=200):
    """Return [(minutes, watts), ...] in time order for the curve behind this Estimate.

    Returns an empty list when there is no curve to draw: a refused Result, or an
    exact match (the Estimate is the Reading itself, so only the point is shown).

    The points are `samples` evenly spaced times across the span of the Readings
    Used, plus each Reading Used and the Target Time themselves, so the curve passes
    exactly through them.
    """
    if result.error or result.exact_match or result.estimate is None:
        return []
    used = sorted(result.readings_used, key=lambda reading: reading.minutes)
    if len(used) < 2:
        return []

    if result.method == "linear":
        evaluate = _linear_segment(used[0], used[-1])
    elif result.method == "lagrange":
        def evaluate(x):
            return methods.lagrange_value(used, x)
    else:
        return []

    start, end = used[0].minutes, used[-1].minutes
    samples = max(2, int(samples))
    step = (end - start) / (samples - 1)
    times = {start + k * step for k in range(samples - 1)}
    times.add(float(end))
    times.update(float(reading.minutes) for reading in used)
    if result.target_minutes is not None:
        times.add(float(result.target_minutes))
    return [(x, evaluate(x)) for x in sorted(times)]


def _linear_segment(left, right):
    """P(t) = P0 + (P1 - P0) * (t - t0) / (t1 - t0), the same line methods.linear walks."""
    t0, p0 = left.minutes, left.watts
    t1, p1 = right.minutes, right.watts
    slope = (p1 - p0) / (t1 - t0)

    def evaluate(t):
        return p0 + slope * (t - t0)

    return evaluate
