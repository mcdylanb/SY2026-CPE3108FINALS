"""Loading a Dataset from a CSV file and saving one to it.

File format (one Reading per line, after a header that names the Dataset's unit):

    # optional comment lines start with '#'
    time,output_W
    06:00,0
    7.5,180

- The header is ``time,output_W`` or ``time,output_kW`` (the unit is case-insensitive).
  A missing or unknown header is refused.
- Times may be HH:MM or decimal hours, mixed within one file.
- Blank lines and lines starting with '#' are skipped.
- Every Reading is checked on load. Problems are reported with FILE LINE NUMBERS,
  and all bad lines are collected into one ValueError rather than stopping at the first.
- The Dataset rules (rules.validate_dataset: negatives, contradicting duplicates,
  fewer than 2 Readings) also run on load, with "Reading N" turned into "Line L".
  Harmless issues (an exact duplicate, Readings out of order) are left in place so
  core.estimate can warn about them.

This module must not import tkinter or matplotlib.
"""

from __future__ import annotations

import csv
import io
import os
import re

from . import rules, units
from .core import Reading
from .timefmt import format_time, parse_time

_OUTPUT_COLUMN = re.compile(r"^output_(\w+)$", re.IGNORECASE)
_READING_N = re.compile(r"\bReading (\d+)\b")
_HEADER_HELP = 'the first line must be "time,output_W" or "time,output_kW"'


def _read_text(path_or_text):
    """A path (str without newlines, or os.PathLike) is read; otherwise it is CSV text."""
    if isinstance(path_or_text, os.PathLike) or (
        isinstance(path_or_text, str) and "\n" not in path_or_text
    ):
        with open(path_or_text, newline="", encoding="utf-8-sig") as handle:
            return handle.read()
    return str(path_or_text)


def _parse_header(fields, line_number):
    """Return the Dataset unit named by the header fields. Raises ValueError."""
    cleaned = [field.strip() for field in fields]
    if len(cleaned) != 2 or cleaned[0].lower() != "time":
        raise ValueError(f"Line {line_number}: missing header; {_HEADER_HELP}.")
    match = _OUTPUT_COLUMN.match(cleaned[1])
    if not match:
        raise ValueError(f"Line {line_number}: missing header; {_HEADER_HELP}.")
    try:
        return units.normalise_unit(match.group(1))
    except ValueError:
        raise ValueError(
            f'Line {line_number}: unknown unit "{match.group(1)}" in header; '
            f"{_HEADER_HELP}."
        ) from None


def load_dataset(path_or_text):
    """Load a Dataset from a CSV file path (or CSV text).

    Returns (rows, unit): rows are the raw (time_text, output_text) pairs in file
    order, so Reading N in later messages is the Nth row; unit is "W" or "kW".
    Raises ValueError listing every bad line by its line number in the file.
    """
    text = _read_text(path_or_text)

    unit = None
    rows = []
    row_lines = []  # file line number of each row
    readings = []  # Readings for the rows that parsed, for the Dataset rules
    reading_lines = []
    errors = []

    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        fields = next(csv.reader([line]))
        if unit is None:
            unit = _parse_header(fields, line_number)
            continue

        if len(fields) != 2:
            errors.append(
                f"Line {line_number}: expected 2 values (time,output), "
                f"found {len(fields)}."
            )
            continue
        raw_time, raw_output = fields[0].strip(), fields[1].strip()
        rows.append((raw_time, raw_output))
        row_lines.append(line_number)

        line_errors = []
        try:
            minutes = parse_time(raw_time)
        except ValueError as exc:
            line_errors.append(f"Line {line_number}: time {exc}")
        try:
            watts = units.to_watts(raw_output, unit)
        except ValueError:
            line_errors.append(f'Line {line_number}: output "{raw_output}" is not a number.')
        if line_errors:
            errors.extend(line_errors)
        else:
            readings.append(Reading(minutes, watts))
            reading_lines.append(line_number)

    if unit is None:
        raise ValueError(f"The file is empty: {_HEADER_HELP}.")

    # Dataset rules, with "Reading N" (position among parsed rows) -> "Line L".
    # (Skip "too few Readings" when that is only because other lines were bad.)
    try:
        if len(readings) >= 2 or not errors:
            rules.validate_dataset(readings)
    except ValueError as exc:
        errors.append(
            _READING_N.sub(
                lambda m: f"Line {reading_lines[int(m.group(1)) - 1]}", str(exc)
            )
        )

    if errors:
        raise ValueError("\n".join(errors))
    return rows, unit


def save_dataset(path, rows, unit):
    """Write rows of (time, output) to a CSV file in the given unit.

    Times are written as HH:MM; outputs as plain numbers in the Dataset's unit.
    Raises ValueError (before writing anything) if a row is invalid.
    """
    unit = units.normalise_unit(unit)
    lines = []
    for position, (raw_time, raw_output) in enumerate(rows, start=1):
        try:
            time_text = format_time(parse_time(raw_time))
        except ValueError as exc:
            raise ValueError(f"Reading {position}: time {exc}") from None
        try:
            output_text = units.format_number(raw_output)
        except (TypeError, ValueError):
            raise ValueError(
                f'Reading {position}: output "{raw_output}" is not a number.'
            ) from None
        lines.append((time_text, output_text))

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(("time", f"output_{unit}"))
    writer.writerows(lines)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        handle.write(buffer.getvalue())
