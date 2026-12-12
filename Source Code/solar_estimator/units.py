"""The Dataset's output unit: W or kW.

The user chooses one unit for the whole Dataset; there is no guessing from magnitude.
Internally every output is stored in watts. These helpers convert typed values into
watts and convert watts back into the Dataset's unit for display.
"""

UNITS = ("W", "kW")
_WATTS_PER_UNIT = {"W": 1.0, "kW": 1000.0}


def normalise_unit(unit):
    """Return "W" or "kW" for any capitalisation of them. Raises ValueError otherwise."""
    text = str(unit).strip()
    for known in UNITS:
        if text.lower() == known.lower():
            return known
    raise ValueError(f'Unknown unit "{text}" (use W or kW).')


def to_watts(value, unit):
    """A value in the given unit -> watts. e.g. to_watts(0.75, "kW") == 750.0"""
    return float(value) * _WATTS_PER_UNIT[normalise_unit(unit)]


def from_watts(watts, unit):
    """Watts -> a value in the given unit. e.g. from_watts(750, "kW") == 0.75"""
    return float(watts) / _WATTS_PER_UNIT[normalise_unit(unit)]


def format_output(watts, unit):
    """Watts shown in the given unit to 2 decimals, e.g. "742.50 W" or "0.74 kW"."""
    unit = normalise_unit(unit)
    return f"{from_watts(watts, unit):.2f} {unit}"


def format_number(value):
    """A plain number for editable fields: no trailing zeros, e.g. 0.7425, 742.5, 700."""
    text = f"{float(value):.9f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text
