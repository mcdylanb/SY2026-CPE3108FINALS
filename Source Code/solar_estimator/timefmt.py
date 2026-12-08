"""Converting times of day between text and minutes since midnight.

Internally every time is an int: minutes since midnight (00:00 -> 0, 23:59 -> 1439).
Only the "HH:MM" format is accepted for now.
"""


def parse_time(raw):
    """Turn "HH:MM" into minutes since midnight. Raises ValueError on bad input."""
    text = str(raw).strip()
    parts = text.split(":")
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        raise ValueError(f'"{text}" is not in HH:MM format.')
    hours, minutes = int(parts[0]), int(parts[1])
    if not (0 <= hours <= 23 and 0 <= minutes <= 59):
        raise ValueError(f'"{text}" is not a valid time of day (00:00-23:59).')
    return hours * 60 + minutes


def format_time(minutes):
    """Turn minutes since midnight back into "HH:MM"."""
    minutes = int(round(minutes))
    return f"{minutes // 60:02d}:{minutes % 60:02d}"
