"""Converting times of day between text and minutes since midnight.

Internally every time is an int: minutes since midnight (00:00 -> 0, 23:59 -> 1439).
Every Dataset lies within a single day, so only 00:00-23:59 is accepted.

Two input formats are accepted, interchangeably (even mixed within one Dataset):

    "HH:MM"        e.g. "13:30", "9:05"
    decimal hours  e.g. "13.5", 13.5, "9", 9  (13.5 h -> 13:30)

Decimal hours that do not land on a whole minute are rounded to the nearest minute
(e.g. 10.01 h = 600.6 min -> 601 min = 10:01). A value that would round up to 24:00
(e.g. 23.995) is rejected, because it is no longer inside the same day.

Times are always displayed as "HH:MM" (see format_time).
"""

import math
import re

_HH_MM = re.compile(r"^(\d{1,2}):(\d{2})$")
_DECIMAL = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")

MINUTES_PER_DAY = 24 * 60
_RANGE_MESSAGE = "is not a valid time of day (00:00-23:59)."


def parse_time(raw):
    """Turn "HH:MM" or decimal hours into minutes since midnight.

    Raises ValueError with a message saying why the input was rejected.
    """
    if isinstance(raw, bool):  # bool is an int subclass; True is not a time
        raise ValueError(f'"{raw}" is not a time (use HH:MM or decimal hours).')
    if isinstance(raw, (int, float)):
        return _decimal_hours_to_minutes(float(raw), str(raw))

    text = str(raw).strip()
    match = _HH_MM.match(text)
    if match:
        hours, minutes = int(match.group(1)), int(match.group(2))
        if not (0 <= hours <= 23 and 0 <= minutes <= 59):
            raise ValueError(f'"{text}" {_RANGE_MESSAGE}')
        return hours * 60 + minutes
    if _DECIMAL.match(text):
        return _decimal_hours_to_minutes(float(text), text)
    raise ValueError(f'"{text}" is not a time (use HH:MM, e.g. 13:30, or decimal hours, e.g. 13.5).')


def _decimal_hours_to_minutes(hours, shown):
    """Decimal hours -> minutes since midnight, rounded to the nearest minute."""
    if not math.isfinite(hours):
        raise ValueError(f'"{shown}" is not a time (use HH:MM or decimal hours).')
    if not 0 <= hours < 24:
        raise ValueError(f'"{shown}" {_RANGE_MESSAGE}')
    # Round half up so e.g. 0.5 min -> 1 min (Python's round() would go to even).
    minutes = int(math.floor(hours * 60 + 0.5))
    if minutes >= MINUTES_PER_DAY:
        raise ValueError(f'"{shown}" rounds to 24:00, which is outside 00:00-23:59.')
    return minutes


def format_time(minutes):
    """Turn minutes since midnight back into "HH:MM"."""
    minutes = int(round(minutes))
    return f"{minutes // 60:02d}:{minutes % 60:02d}"
