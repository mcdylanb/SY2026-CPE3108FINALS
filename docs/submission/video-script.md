# Solar Output Estimator — Demo Video Script (3 members, recorded separately)

**Hard limit: 6:00 total.** Target **~5:30** to leave room for transitions.
Narration pace ≈ 140 words/minute. Each part below is sized to its time budget,
so read it at a normal pace rather than adding to it.

| Part | Speaker | Brief requirement covered | Target length |
|---|---|---|---|
| 1 | **Member A** — [name] | (1) Project concept and features | 1:45 |
| 2 | **Member B** — [name] | (2) Input–output scenarios incl. special cases | 2:00 |
| 3 | **Member C** — [name] | (3) Implementation of the solution | 1:45 |
| | | **Total** | **5:30** |

---

## Recording rules (everyone follows these so the clips match)

1. **Same build:** `git pull` first, then run `python3 main.py` from `Source Code/`.
2. **Screen:** record the **program window only**, or full screen at **1920×1080**.
   Maximise the program window. Increase the font or zoom in the editor (Part 3) so code is readable.
3. **Audio:** use a headset or earphone mic in a quiet room. Do a 5-second test and listen back.
   Leave about 1 second of silence at the start and end of your clip so it can be trimmed.
4. **Face cam (optional):** if one person uses a small face cam in the corner, everyone should.
5. **Tools:** OBS Studio (free, all OSes), the macOS screenshot toolbar (`⇧⌘5`), or the Windows
   Snipping Tool screen recorder. Export to **MP4**.
6. **File name:** `Part1-A-[FamilyName].mp4`, `Part2-B-…`, `Part3-C-…`. Upload them to the
   shared drive folder: [link].
7. **Retakes are cheap.** Pause between sections. The editor can cut out mistakes, so you
   don't need one perfect take.
8. **Time yourself.** If your clip runs more than 15 s over its target, trim the narration,
   not the demo.

`[SCREEN: …]` = what to show / do. Plain text = what to say.

---

## PART 1 — Member A: Concept and Features (≈1:45, ~230 words)

**[SCREEN: Program open, empty table. Title visible.]**

> Hi, we are Group [XX] — [Name A], [Name B], and [Name C] — and this is our
> CPE 3108 Project 1, the **Solar Output Estimator**.
>
> Solar panels are usually checked at intervals, say once an hour. But sometimes we need
> the output at a time with no reading, like 10:30. Our program estimates it using
> **numerical interpolation**: it takes the readings we do have and builds a function
> that passes through them.

**[SCREEN: Click Load CSV → `samples/clear_day.csv`. Table fills; plot shows grey points.]**

> The input is a set of time-stamped readings. Here's a sunny day, measured every hour
> from 6 AM to 6 PM. Times can be typed as hours and minutes or as decimal hours, and
> output can be in watts or kilowatts.

**[SCREEN: Point at Unit box (W/kW), Add/Edit/Delete buttons, Load/Save CSV.]**

> You can type readings directly, edit or delete them, switch units, or load and save CSV files.

**[SCREEN: Type 10:30 in Target Time, Method = Linear, press Estimate. Then switch to Lagrange, Points 4, Estimate.]**

> Then we enter the **target time** and choose a method: **Linear** or **Lagrange**
> interpolation. Both are written by hand in our own code. The program uses no numerical library.

**[SCREEN: Gesture over the Result, the plot, then expand "Calculation steps".]**

> The output shows the **estimate**, the **readings used** in the calculation, a **plot** of
> the data and the curve, and the full **calculation steps**, so every answer can be checked by hand.
> [Name B] will now show what the program does with different inputs.

---

## PART 2 — Member B: Input–Output Scenarios and Special Cases (≈2:00, ~270 words)

**[SCREEN: clear_day.csv loaded, target 10:30, Linear → Estimate. Result: 835.00 W.]**

> Let's start with the sunny day at 10:30. **Linear** uses the two neighbouring readings,
> 10:00 and 11:00, and gives **835 watts**.

**[SCREEN: Switch to Lagrange, Points 4 → Estimate. 843.13 W. Point at the 4 blue dots on the plot.]**

> **Lagrange** with four points uses the four nearest readings, 9 to 12, and gives
> **843.13 watts**. It's a bit higher because the curve bends toward the noon peak, and a straight line misses that.

**[SCREEN: Type 13.25 as target → Estimate (Linear: 885.00 W).]**

> Decimal hours work too: 13.25 means 1:15 PM.

**[SCREEN: Load `cloudy_day.csv`, target 12:30. Linear → 635.00 W, Lagrange 4 → 611.25 W.]**

> On a cloudy day, output drops suddenly at 1 PM. Here the two methods disagree:
> 635 versus 611 watts. Lagrange is pulled by the readings around the dip.

Now the special cases.

**[SCREEN: Load `clear_day.csv`. Target 12:00 → "980.00 W (exact match)".]**

> If the target time matches a reading exactly, we return that reading. No interpolation is needed.

**[SCREEN: Target 05:30 → red refusal message.]**

> A time outside the data is **refused**. Interpolation can't estimate beyond the data,
> so we never extrapolate.

**[SCREEN: Target 25:00 → red error. Then add a reading with output -5 → red error.]**

> Invalid times and negative outputs are rejected with a clear message.

**[SCREEN: Load `sparse.csv`, target 07:00, Lagrange 4 → 0 W with amber warning; plot marks raw value below zero. Then Linear → 71.43 W.]**

> With only four widely spaced readings, the Lagrange curve swings to **minus 120 watts**.
> That's impossible for a panel, so we clamp it to zero and warn the user. Linear gives 71 watts.

**[SCREEN: Load `messy.csv` → estimate → amber warnings. Then Load `invalid.csv` → red error listing lines.]**

> Messy files with unsorted readings and duplicates are cleaned up, and we show warnings.
> Broken files are refused, and the error names every bad line.
> [Name C] will explain how it works inside.

---

## PART 3 — Member C: Implementation (≈1:45, ~230 words)

**[SCREEN: Code editor, `Source Code/` folder tree visible.]**

> The program is written in **Python**, with a Tkinter interface. matplotlib is used only to draw the plot.
> We kept the math separate from the interface: **core.py** has one function, `estimate`,
> which takes the raw input and returns the result. The GUI just displays it.

**[SCREEN: Open `core.py`, scroll slowly through `estimate()`.]**

> `estimate` parses the times into minutes since midnight and converts outputs to watts.
> It then applies our rules: at least two readings, no negatives, duplicates handled, sorted by time,
> and the target must be inside the data range. Next it checks for an exact match and runs the method.
> Finally it clamps negative results.

**[SCREEN: Open `methods.py` → `linear()`. Highlight the slope line.]**

> **Linear** finds the two readings around the target and applies
> y-zero plus the slope times the distance from x-zero.

**[SCREEN: Scroll to `nearest_readings()` and `lagrange_value()`. Highlight the two loops.]**

> **Lagrange** first picks the *n* readings nearest the target. Then, for each reading, the inner
> loop builds its basis polynomial L-i as a product of (x minus x-j) over (x-i minus x-j).
> The outer loop adds y-i times L-i. That is the Lagrange formula, written directly in code.

**[SCREEN: Back to the program → expand Calculation steps for the 10:30 Lagrange example.]**

> The same values appear in the Calculation steps panel. We checked them by hand,
> and both match the program: 835 for Linear and 843.125 for Lagrange.

**[SCREEN: Terminal: `python3 -m unittest discover -s tests` → "Ran 90 tests … OK".]**

> Finally, 90 automated tests check the methods and every special case. All of them pass.
> Thank you for watching!

---

## Editor checklist (one person assembles)

- [ ] Order the clips Part 1 → 2 → 3. Trim the dead air at the start and end of each.
- [ ] Optional: add a 2–3 s title card ("Group XX — Solar Output Estimator") and a name label for each speaker.
- [ ] **Total length ≤ 6:00.** Check this before exporting.
- [ ] Export MP4 1080p and upload it to YouTube (**Unlisted** or **Public**) or Google Drive (**Anyone with the link → Viewer**).
- [ ] Open the link in a private/incognito window to confirm that anyone can watch it.
- [ ] Paste the link into `link.txt` at the repo root, replacing the placeholder.
