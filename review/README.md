# Milestone 5 review package

| Figure | PNG | Vector PDF |
| --- | --- | --- |
| Sensitivity analysis | [View](three-figures/01-Sensitivity.png) | [Download](three-figures/01-Sensitivity.pdf) |
| What-if scenarios | [View](three-figures/02-What-If.png) | [Download](three-figures/02-What-If.pdf) |
| Monte Carlo simulation | [View](three-figures/03-Monte-Carlo.png) | [Download](three-figures/03-Monte-Carlo.pdf) |

See [Figure-Captions.md](Figure-Captions.md) for English captions and
interpretation. To redraw the three figures using the bundled solver results,
run these commands from the repository root with Python 3.12.

```bash
python -m pip install matplotlib
python review/plot_three_figures.py
```

The script writes three PNGs and three single-page PDFs to `review/three-figures/`.
Plotting reads the committed CSV and JSON data and requires no Gurobi license.
To generate fresh solver results and figures, follow the [project README](../README.md#milestone-5-analyses).

Open [index.html](index.html) in a browser for the sensitivity charts,
filterable scenario table and Monte Carlo figures. The three sensitivity
charts are also available in [one PDF](Sensitivity-Charts.pdf).
From the repository root, run `python review/plot_sensitivity.py` and then
`python review/build_dashboard.py review` to regenerate the charts and page
from the saved data. The plot script uses Matplotlib.
The page runs offline. The [review PDF](Milestone-5-Review.pdf) fills the
results in the supplied nine-page report. The source supplied for this review
was a PDF, so its LaTeX project still needs the corresponding edits before a
submission is made from Overleaf.

The project README has the commands for reproducing the analyses. This package
includes the daily assignment, validation summaries, scenario CSV, simulation
CSV and plots. Start with `data/whatif_results.csv` for Section 5.1–5.5 and
`data/mc_summary.json` for Section 5.6. The what-if CSV includes solver statuses,
unrounded costs, daily and annualized cost changes, passengers above capacity,
and flight counts by aircraft type.

## Verification against the teammate's v2 scripts

- The baseline solution passed independent validation. The existing test suite
  passed all 56 tests. All four baseline summaries matched the reported
  results, including the 192 of 202 aircraft-type matches and 85.4% system
  load factor.
- The v2 what-if script can group a failed command with an infeasible model
  and can read stale results when reusing an output directory. The included
  runner refuses nonempty output folders and saves the actual solver status.
  The complete rerun produced 15 optimal and eight proven infeasible cases.
- The 20-draw Monte Carlo check matched the first 20 draws of the full
  500-draw run. The v2 script reproduced fixed-plan outcomes. It compared
  changes against a freshly solved baseline that was equally optimal but
  differed on four flights, and its default solver tolerance produced three
  re-optimized objectives above fixed-plan costs. The included analysis uses
  the recorded assignment for comparison and solves with zero relative MIP
  gap. The median is 2 changed flights, with a 95th percentile of about 15.

## Report consistency checks

| Topic | Rerun finding |
| --- | --- |
| Spill value | Both tested multipliers keep operating cost and fleet mix constant. Two assignments swap at equal cost when the spill value doubles. |
| Demand uncertainty | Perfect-foresight re-optimization saves USD 1,324 per day on average, or 0.038% of fixed-plan cost. Lower demand can reduce existing spill, which has a floor at zero. |
| Fleet size | An additional A330 saves USD 0 per day. Losing one 717 or one A321neo is infeasible. |
| Fleet renewal | Replacing two 717s saves USD 27,418 per day (USD 10.0M annually, before acquisition). Replacing four is infeasible. |
| Operating stress | The existing fleet cannot absorb five extra turnaround minutes. At +15 minutes, adding four aircraft of each type is the first feasible equal-addition scenario tested. The +10% and +20% hourly cost cases keep the aircraft mix constant. |
| Demand growth | Spill cost rises by USD 143,850 from a multiplier of 1.10 to 1.20 and USD 232,410 from 1.20 to 1.30. Two assignments swap at equal cost in each of the 1.10 and 1.30 cases. |

Costs are model estimates for the representative day. Annualized values
multiply the daily estimates by 365. The Monte Carlo savings assume advance
knowledge of the sampled demand.
