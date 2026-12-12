# Solar Output Estimator — Project Documentation (DRAFT)

> **How to use this draft:** this is content to paste into the official CPE 3108
> documentation template. Move each section under the matching heading in the
> template; if the template has a heading this draft lacks, tell Claude and it can
> be written. Fill in every `[bracketed]` placeholder. Do NOT put this .md file in
> the "Project Documentation" folder — only the finished template document goes there.
>
> Every number in the test tables was produced by running the actual program
> (`estimate()` in `Source Code/solar_estimator/core.py`) on the sample files.

---

## Title Page

- **Project:** Project 1 — Solar Output Estimator
- **Course:** CPE 3108 — Numerical Methods, First Semester, AY 2026–2027
- **Group:** Group [XX]
- **Members:** [Family Name, First Name] · [Family Name, First Name] · [Family Name, First Name]
- **Instructor:** [Name]
- **Date submitted:** [Date]

---

## 1. Introduction

Solar panels are monitored by taking power readings at intervals — every hour, or
whenever someone checks the inverter. Often we need the panel's output at a time
when no reading was taken: to fill a gap in a log, to compare two panels at the same
moment, or to estimate energy produced over part of the day.

Interpolation solves this problem. Given measured points, it builds a function that passes
through them and evaluates it at the time of interest. The **Solar Output Estimator**
is a desktop program that takes time-stamped solar panel readings and a target time,
and estimates the panel's output at that time using **Linear** or **Lagrange**
interpolation. Both methods are implemented by hand in our own code.

## 2. Objectives

1. Accept time-stamped solar panel readings (time in HH:MM or decimal hours, output in
   W or kW) and a target time.
2. Estimate the output at the target time with a hand-written numerical interpolation
   method (Linear or Lagrange) — no numerical libraries.
3. Display the estimate together with the input readings used in the calculation.
4. Handle special and invalid inputs safely and explain the problem to the user.
5. Show the calculation step by step and plot the result so the estimate can be
   checked and understood.

## 3. Scope and Limitations

**Scope**
- One day of readings per dataset (times 00:00–23:59).
- Two methods: Linear interpolation and Lagrange interpolation (2–6 nearest points, or All).
- Input by typing readings into a table, or by loading a CSV file; datasets can be saved to CSV.
- Output: the estimate, the readings used, a plot, and step-by-step calculations.

**Limitations**
- **No extrapolation.** Target times before the first or after the last reading are
  refused, because interpolation is only reliable inside the data range.
- Times are resolved to the nearest minute.
- The estimate is only as good as the readings: interpolation cannot know about a
  cloud that passed between two readings.
- High-degree Lagrange polynomials through widely spaced readings can oscillate
  (Runge's phenomenon). The program limits Lagrange to the nearest points and
  clamps impossible negative values to 0 with a warning.

## 4. Theoretical Background

### 4.1 Linear interpolation

Given the two readings that bracket the target time, (x₀, y₀) and (x₁, y₁) with
x₀ ≤ x ≤ x₁, the estimate is the point on the straight line joining them:

```
P(x) = y₀ + (y₁ − y₀) · (x − x₀) / (x₁ − x₀)
```

It is simple, always stays between the two readings (so it can never go negative
when the readings are non-negative), and needs only the two neighbouring readings. Its
weakness is that it ignores curvature: on a curved output profile (a sunny day's
bell shape) it slightly underestimates near the peak.

### 4.2 Lagrange interpolation

Given n readings (x₀, y₀), …, (xₙ₋₁, yₙ₋₁), the Lagrange polynomial is

```
Lᵢ(x) = ∏ (x − xⱼ) / (xᵢ − xⱼ)      over all j ≠ i
P(x)  = Σ yᵢ · Lᵢ(x)                  for i = 0 … n−1
```

Each basis polynomial Lᵢ equals 1 at its own reading's time and 0 at every other
reading's time, so P passes exactly through all n readings. P has degree n − 1, so it
can follow curvature that linear interpolation misses. Using more points does not
always help: with widely spaced or irregular data, a high-degree polynomial can swing
far above or below the data between the readings.

### 4.3 Choosing the points for Lagrange

The program uses the **n readings nearest the target time** (a sliding window;
ties go to the earlier reading). Keeping the window local keeps the polynomial's
degree low and its behaviour near the target well-controlled. The user can choose
n = 2–6 or All (default 4). With n = 2, Lagrange gives the same answer as Linear.

## 5. Methodology / Program Design

### 5.1 Algorithm

1. **Read input:** readings (time, output), the dataset unit (W or kW), the target
   time, the method, and (for Lagrange) the number of points.
2. **Parse and convert:** times → minutes since midnight (HH:MM or decimal hours);
   outputs → watts internally.
3. **Validate the dataset:**
   - at least 2 readings with different times;
   - no negative outputs;
   - duplicate time with the same output → keep one, warn;
   - duplicate time with different outputs → refuse;
   - unsorted readings → sort by time, warn.
4. **Validate the target time:** it must lie inside the data range (no extrapolation).
5. **Exact match:** if the target equals a reading's time, return that reading
   (no interpolation needed).
6. **Interpolate:**
   - Linear → find the bracketing pair, apply the linear formula.
   - Lagrange → pick the n nearest readings, evaluate Σ yᵢ·Lᵢ(x).
7. **Post-check:** if the raw result is negative, clamp it to 0 and warn
   (a panel cannot produce negative power).
8. **Output:** the estimate (in the dataset's unit), the readings used, warnings,
   the calculation steps, and the plot.

### 5.2 Flowchart

> [Insert flowchart image here. Suggested boxes, top to bottom:
> Start → Input readings, unit, target, method → Parse times/outputs →
> ⟨Valid?⟩ —no→ Show error → End
> → Validate dataset (≥2, no negatives, duplicates, sort) → ⟨OK?⟩ —no→ Show error
> → ⟨Target inside data range?⟩ —no→ "can't estimate beyond the data"
> → ⟨Exact match?⟩ —yes→ Estimate = that reading
> → ⟨Method?⟩ Linear: bracketing pair + formula / Lagrange: n nearest + Σ yᵢLᵢ(x)
> → ⟨Result < 0?⟩ —yes→ clamp to 0 + warning
> → Display estimate, readings used, steps, plot → End]

### 5.3 Program structure

The program is written in **Python 3.10+**. The GUI uses **Tkinter**, and the plot uses
**matplotlib**, which only draws the chart. The interpolation math uses no numerical
libraries.

| Module | Responsibility |
|---|---|
| `main.py` | Starts the program; checks that Tkinter is installed. |
| `core.py` | `estimate()` — the single entry point: parses input, applies rules, runs the method, returns a Result. |
| `methods.py` | Hand-written Linear and Lagrange interpolation, and nearest-point selection. |
| `rules.py` | Dataset and target-time rules (the special cases). |
| `timefmt.py` | HH:MM / decimal-hour parsing and formatting. |
| `units.py` | W ↔ kW conversion. |
| `csvio.py` | Load/save CSV datasets, with line-numbered errors. |
| `steps.py` | Builds the "Calculation steps" text. |
| `curve.py` | Points for the plotted curve, using the same Lagrange/Linear math. |
| `plot.py` | Draws the plot. |
| `gui.py` | The Tkinter window. |

The core (`core.py`, `methods.py`, `rules.py`) does not import Tkinter or matplotlib,
so it can be tested on its own and the GUI cannot change the math.

### 5.4 Key code: the interpolation methods

```python
def linear(readings, target_minutes):
    for left, right in zip(readings, readings[1:]):
        if left.minutes <= target_minutes <= right.minutes:
            t0, p0 = left.minutes, left.watts
            t1, p1 = right.minutes, right.watts
            slope = (p1 - p0) / (t1 - t0)
            estimate = p0 + slope * (target_minutes - t0)
            return estimate, [left, right]


def lagrange_value(used, x):
    value = 0.0
    for i, reading_i in enumerate(used):
        x_i, y_i = reading_i.minutes, reading_i.watts
        basis = 1.0
        for j, reading_j in enumerate(used):
            if j == i:
                continue
            x_j = reading_j.minutes
            basis *= (x - x_j) / (x_i - x_j)
        value += y_i * basis
    return value
```

### 5.5 User interface

> [Insert screenshot of the main window here, with a dataset loaded and an estimate shown.]

- **Left side (input):** the readings table with a W/kW unit selector, Add/Edit/Delete,
  Load CSV / Save CSV, Target Time, Method (Linear/Lagrange), and Points (Lagrange only).
- **Right side (output):** the plot (all readings, readings used, the interpolating
  curve, the estimate), the result (estimate + readings used + warnings), and an
  expandable **Calculation steps** panel showing the formula with the numbers
  substituted in.
- Errors appear in red inside the window and warnings in amber. The program shows no pop-ups.

## 6. Worked Example (hand calculation vs. program)

**Data:** `clear_day.csv`, a sunny day with hourly readings from 06:00 to 18:00.
**Target time:** 10:30 (x = 10.5 h).

### Linear
The bracketing readings are (10:00, 760 W) and (11:00, 910 W).

```
P(10.5) = 760 + (910 − 760)(10.5 − 10)/(11 − 10) = 760 + 150(0.5) = 835 W
```
Program output: **835.00 W** ✔

### Lagrange (4 points)
The 4 readings nearest 10:30 are (9, 560), (10, 760), (11, 910), (12, 980), with x in hours.

```
L₀ = (10.5−10)(10.5−11)(10.5−12) / ((9−10)(9−11)(9−12))     =  0.375 / −6 = −0.0625
L₁ = (10.5−9)(10.5−11)(10.5−12)  / ((10−9)(10−11)(10−12))   =  1.125 /  2 =  0.5625
L₂ = (10.5−9)(10.5−10)(10.5−12)  / ((11−9)(11−10)(11−12))   = −1.125 / −2 =  0.5625
L₃ = (10.5−9)(10.5−10)(10.5−11)  / ((12−9)(12−10)(12−11))   = −0.375 /  6 = −0.0625

P(10.5) = 560(−0.0625) + 760(0.5625) + 910(0.5625) + 980(−0.0625)
        = −35 + 427.5 + 511.875 − 61.25 = 843.125 W
```
Program output: **843.13 W** ✔ (the program computes with minutes since midnight; the
Lᵢ are ratios of time differences, so minutes and hours give the same result).

## 7. Testing and Results

### 7.1 Normal input–output scenarios

| # | Dataset | Target | Method | Readings used | Estimate |
|---|---|---|---|---|---|
| 1 | clear_day | 10:30 | Linear | 10:00, 11:00 | 835.00 W |
| 2 | clear_day | 10:30 | Lagrange (2) | 10:00, 11:00 | 835.00 W (same as Linear) |
| 3 | clear_day | 10:30 | Lagrange (3) | 09:00–11:00 | 841.25 W |
| 4 | clear_day | 10:30 | Lagrange (4) | 09:00–12:00 | 843.13 W |
| 5 | clear_day | 10:30 | Lagrange (All 13) | 06:00–18:00 | 840.72 W |
| 6 | clear_day | 13.25 (decimal = 13:15) | Linear | 13:00, 14:00 | 885.00 W |
| 7 | clear_day | 13.25 | Lagrange (4) | 12:00–15:00 | 891.72 W |
| 8 | cloudy_day | 12:30 | Linear | 12:00, 13:00 | 635.00 W |
| 9 | cloudy_day | 12:30 | Lagrange (4) | 11:00–14:00 | 611.25 W |
| 10 | sparse | 10:30 | Linear | 09:30, 12:00 | 550.00 W |
| 11 | sparse | 10:30 | Lagrange (4) | 06:00, 09:30, 12:00, 18:00 | 545.17 W |

### 7.2 Special cases

| # | Case | Input | Program behaviour |
|---|---|---|---|
| S1 | Exact match | clear_day, target 12:00 | 980.00 W, marked "(exact match)", no interpolation |
| S2 | Before data range | clear_day, target 05:30 | Refused: "Target Time is outside the Readings (06:00–18:00); interpolation can't estimate beyond the data" |
| S3 | After data range | clear_day, target 19:00 | Refused (same message) |
| S4 | Invalid time | target 25:00 | Refused: "25:00" is not a valid time of day (00:00-23:59) |
| S5 | Too few readings | one reading only | Refused: "At least 2 Readings are needed to estimate." |
| S6 | Negative output | (11:00, −5 W) | Refused: "Reading 2 (11:00) has negative output −5 W; solar output can't be negative." |
| S7 | Conflicting duplicate | 09:00 = 500 W and 09:00 = 600 W | Refused, naming both readings |
| S8 | Harmless duplicate + unsorted + mixed formats | messy.csv, target 10:30, Linear | 815.00 W, with warnings "Reading 6 (10:00) duplicates Reading 4; kept only one." and "Readings were sorted by time." |
| S9 | Negative Lagrange result | sparse, target 07:00, Lagrange (4) | Raw −120.68 W → clamped to 0 W, with a warning. Linear gives 71.43 W |
| S10 | More points than readings | 3 readings, Lagrange (5), target 10:00 | 775.00 W, with the warning "Only 3 Readings available; using all 3 (asked for 5)" |
| S11 | Invalid CSV | invalid.csv | Nothing loaded; error lists Line 7 (12:75 invalid) and Lines 6 & 8 (11:00 with different outputs) |
| S12 | kW unit | Unit set to kW | Inputs and estimate shown in kW; switching unit converts the table |

### 7.3 Automated tests

The core is covered by **90 automated unit tests** (Python `unittest`, run with
`python -m unittest discover -s tests`). They check both methods, time and unit parsing,
dataset rules, CSV loading and saving, calculation steps, and the plotted curve. All
tests pass. One optional test cross-checks Lagrange against numpy. It is skipped when numpy
is not installed, and numpy is never used by the program.

> [Optional: screenshot of the test run output.]

## 8. Discussion / Analysis of Results

- **Linear vs. Lagrange on smooth data (clear day).** At 10:30, Linear gives 835 W
  and 4-point Lagrange gives 843.13 W. The output curve bends downward toward the noon
  peak, so the straight line between 10:00 and 11:00 sits slightly *below* the true
  curve. Lagrange follows the curvature, and the 3-point, 4-point and All-point Lagrange
  results agree closely (841–843 W). That agreement suggests Lagrange is the better estimate here.
- **Sudden changes (cloudy day).** A cloud drops output to 320 W at 13:00. At 12:30,
  Linear gives 635 W and Lagrange gives 611.25 W. Near an abrupt change, a polynomial
  through several points is pulled by readings on both sides and can over- or under-shoot.
  Linear only trusts the two neighbours, which is often more reasonable here.
- **Widely spaced data (sparse).** With only four readings spread over 12 hours, the
  cubic through them dips to −120.68 W at 07:00, which is physically impossible. Linear gives
  71.43 W. This is the oscillation risk of polynomial interpolation, which is why the
  program clamps negative results, warns the user, and lets them choose fewer points.
- **More points is not automatically better.** Using all 13 clear-day points (degree 12)
  gave 840.72 W, which is no better than 4 points, and high degrees grow less stable
  away from the centre of the data.
- **When to use which:** use Lagrange with 3–4 points for smooth, regularly spaced readings.
  Use Linear for irregular or sparse data, or when there are sudden changes.

## 9. Conclusion

The Solar Output Estimator meets the project requirements. It accepts time-stamped readings
and a target time, estimates the output with hand-written Linear or Lagrange
interpolation, and displays the estimate together with the readings used. It handles
special cases safely: it refuses to extrapolate, detects invalid, negative, duplicate and
unsorted data, and clamps impossible negative results. The calculation-steps panel and the plot
make each estimate checkable by hand. The worked example and the tests confirm that the program's
results match manual computation.

**Recommendations:** support multi-day datasets; add other methods (e.g. Newton's
divided differences or cubic splines, which avoid high-degree oscillation); and
estimate energy (Wh) over an interval by numerical integration.

## 10. References

- [Course textbook / lecture notes — CPE 3108 Numerical Methods]
- Chapra, S. C., & Canale, R. P. *Numerical Methods for Engineers*, McGraw-Hill. (Interpolation chapter)
- Burden, R. L., & Faires, J. D. *Numerical Analysis*, Cengage. (Lagrange polynomial)
- Python Software Foundation. *Python 3 documentation — tkinter, unittest*. https://docs.python.org/3/
- Matplotlib Development Team. *Matplotlib documentation*. https://matplotlib.org/

## Appendix A — User Manual

See `Source Code/Instructions.txt` (requirements, install, run, how to use, CSV format,
special cases). Copy or summarise it here if the template asks for a user manual.

## Appendix B — Member Contributions

| Member | Contributions |
|---|---|
| [Member 1] | [e.g. Linear method, rules/special cases, testing] |
| [Member 2] | [e.g. Lagrange method, calculation steps, plot] |
| [Member 3] | [e.g. GUI, CSV I/O, documentation, video editing] |
