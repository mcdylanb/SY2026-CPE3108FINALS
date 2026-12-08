"""The plot of Readings, the curve, and the Estimate, drawn with matplotlib in a Tk frame.

matplotlib is used for drawing only: every value on the plot comes from the core
and curve.py (hand-written math, see docs/adr/0001-hand-written-interpolation.md).

Importing this module needs matplotlib; gui.py imports it defensively so the rest
of the app still works without it.
"""

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MultipleLocator

from . import units
from .curve import curve_points
from .timefmt import format_time

READING_COLOUR = "#9e9e9e"
USED_COLOUR = "#1565c0"
CURVE_COLOUR = "#2e7d32"
ESTIMATE_COLOUR = "#e65100"
ZERO_COLOUR = "#616161"

# Candidate spacings for the HH:MM ticks, in minutes.
_TICK_STEPS = (5, 10, 15, 30, 60, 120, 180, 240, 360)
_MAX_TICKS = 8


def _method_title(result):
    if result.method == "lagrange":
        if result.exact_match:
            return "Lagrange Method"
        return f"Lagrange Method ({len(result.readings_used)} points)"
    return f"{result.method.capitalize()} Method"


def _hhmm(minutes, _position=None):
    """Tick label: minutes since midnight as HH:MM (blank outside the day)."""
    if minutes < 0 or minutes >= 24 * 60:
        return ""
    return format_time(minutes)


class ResultPlot:
    """A matplotlib figure embedded in a Tk frame, redrawn for each Estimate."""

    def __init__(self, frame):
        self.figure = Figure(figsize=(5, 3), dpi=100)
        self.axes = self.figure.add_subplot(1, 1, 1)
        self.canvas = FigureCanvasTkAgg(self.figure, master=frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self.clear()

    def clear(self, readings=(), unit="W"):
        """Show only the Readings (or nothing), e.g. after a refused Result."""
        self._start(unit, "No Estimate")
        if readings:
            self._draw_readings(readings, unit)
        self._finish([r.minutes for r in readings], ())

    def show(self, result, readings):
        """Draw all Readings, the Readings Used, the curve and the Estimate.

        result:   a successful core.Result
        readings: every Reading in the Dataset (core.Reading, watts)
        """
        if result.error:
            self.clear(readings, result.unit)
            return
        unit = result.unit
        self._start(unit, _method_title(result))
        ax = self.axes

        if readings:
            self._draw_readings(readings, unit)

        curve = curve_points(result)
        if curve:
            ax.plot(
                [x for x, _ in curve], [units.from_watts(y, unit) for _, y in curve],
                color=CURVE_COLOUR, linewidth=1.6, label=f"{result.method.capitalize()} curve",
                zorder=2,
            )

        used = result.readings_used
        ax.scatter(
            [r.minutes for r in used], [units.from_watts(r.watts, unit) for r in used],
            s=55, color=USED_COLOUR, edgecolors="white", linewidths=0.8,
            label="Readings Used", zorder=3,
        )

        target = result.target_minutes
        ax.scatter(
            [target], [units.from_watts(result.estimate, unit)], marker="*", s=220,
            color=ESTIMATE_COLOUR, edgecolors="black", linewidths=0.6,
            label=f"Estimate at {format_time(target)}", zorder=4,
        )
        raw = result.raw_estimate
        if raw is not None and raw != result.estimate:
            ax.scatter(
                [target], [units.from_watts(raw, unit)], marker="o", s=60,
                facecolors="none", edgecolors=ESTIMATE_COLOUR, linewidths=1.4,
                label="Raw estimate (before clamping)", zorder=4,
            )

        times = [r.minutes for r in readings] + [r.minutes for r in used] + [target]
        self._finish(times, curve)

    # ----------------------------------------------------------------- helpers

    def _start(self, unit, title):
        ax = self.axes
        ax.clear()
        ax.axhline(0, color=ZERO_COLOUR, linestyle="--", linewidth=1, label="0 output", zorder=1)
        ax.set_title(title)
        ax.set_xlabel("Time (HH:MM)")
        ax.set_ylabel(f"Output ({unit})")
        ax.grid(True, alpha=0.25)

    def _draw_readings(self, readings, unit):
        self.axes.scatter(
            [r.minutes for r in readings], [units.from_watts(r.watts, unit) for r in readings],
            s=14, color=READING_COLOUR, label="Readings", zorder=2,
        )

    def _finish(self, times, curve):
        ax = self.axes
        times = list(times) + [x for x, _ in curve]
        if times:
            start, end = min(times), max(times)
            span = max(end - start, 1)
            step = next((s for s in _TICK_STEPS if span / s <= _MAX_TICKS), _TICK_STEPS[-1])
            margin = span * 0.04
            ax.set_xlim(start - margin, end + margin)
            ax.xaxis.set_major_locator(MultipleLocator(step))
        ax.xaxis.set_major_formatter(FuncFormatter(_hhmm))
        ax.legend(loc="best", fontsize="small")
        self.figure.tight_layout()
        self.canvas.draw_idle()
