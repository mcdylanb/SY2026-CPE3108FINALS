# Solar Output Estimator

CPE 3108 Numerical Methods final project: a Tkinter desktop app that estimates a solar
panel's power output at a chosen time of day by interpolating between measured Readings
(Linear or Lagrange, both written by hand). It shows the Estimate, the Readings Used, a
plot, and the calculation steps.

## Run it

Needs Python 3.10+, Tkinter (Linux: `python3-tk` / `tk` / `python3-tkinter`) and,
for the plot, matplotlib.

```sh
cd "Source Code"
pip install -r requirements.txt
python main.py                          # python3 on macOS/Linux
python -m unittest discover -s tests -v # run the tests
```

Full instructions for graders: [`Source Code/Instructions.txt`](Source%20Code/Instructions.txt).

## Where things are

| Path | What |
| --- | --- |
| `Source Code/` | The program (`main.py`, `solar_estimator/`), sample CSVs, tests, `Instructions.txt` |
| `Project Documentation/` | The project documentation (filled-in template) goes here |
| `link.txt` | Public link to the demo video |
| `make_submission.py` | Builds the submission zip |
| `GLOSSARY.md`, `docs/` | Domain language and design decisions (not submitted) |
| `CPE3108_ProrammingTask_1.pdf` | The project brief |

## Build the submission zip

```sh
python make_submission.py --group 07 --names Santos Reyes Cruz
```

This writes `Group07-Santos-Reyes-Cruz.zip` in the repo root containing exactly
`Project Documentation/`, `link.txt` and `Source Code/` (no caches, venvs or git files).
It warns if the documentation folder is still empty or `link.txt` has no video link.
Tests for the script: `python -m unittest test_make_submission -v`.
