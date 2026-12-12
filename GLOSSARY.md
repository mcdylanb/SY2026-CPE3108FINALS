# Solar Output Estimator

Estimates a solar panel's power output at a chosen time of day by interpolating between measured readings from that same day.

## Language

**Reading**:
One measured data point from the panel: a time of day paired with the power output measured at that time.
_Avoid_: Sample, data point, record, entry

**Dataset**:
The full set of Readings supplied for one estimation, all from a single day (00:00–23:59) and all in one output unit (W or kW).
_Avoid_: Table, input data, log

**Data Range**:
The span of time from the earliest to the latest Reading in a Dataset. Estimates are only made for Target Times inside it.
_Avoid_: Domain, interval, time window

**Target Time**:
The time of day, within the same day as the Dataset, at which the user wants the output estimated.
_Avoid_: Query time, input time, x-value

**Estimate**:
The computed power output at the Target Time. When the Target Time matches a Reading exactly, the Estimate equals that Reading's output and is marked as an exact match.
_Avoid_: Prediction, result, answer, interpolated value

**Readings Used**:
The subset of the Dataset that the chosen method actually used to compute an Estimate.
_Avoid_: Input points, nodes, selected data

**Method**:
The interpolation technique used to compute an Estimate: Linear or Lagrange.
_Avoid_: Algorithm, mode, formula
