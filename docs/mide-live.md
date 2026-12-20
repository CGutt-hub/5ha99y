# wellwatch live on this website

`/wellwatch/live/` shows the latest MiDe measurement (sonar, health notes)
and the depth trend of every well over time. The well list contains **all**
wells found in the measurement (no top-N cut, count in `n_wells`); each well
expands to investigate its semantic reading and uncertainty, health note,
per-well trend (delta vs. its previous measurement of the same `concept_id`
plus a depth sparkline from the history series), sources/domains, indicators
and components, and every member signal with link, trust tier and assignment
evidence hits. Data lives in `static/wellwatch/data/latest.json` (latest
measurement) and `static/wellwatch/data/history.json` (accumulated trend
points, one per measurement, gaps stay gaps).

Colour logic (legend on the page, `verdict`/`epsilon` in the snapshot):
**red** = dangerous, too deep (`P_escape < ε = 50%`) or health level
“high concern”; **yellow** = borderline, `P_escape` within 10 percentage
points above ε, or the uncertainty band crosses ε (`p_escape_low < ε`), or
health level “concern”; **green** = within the criterion including the band.
A search box filters the full list by reading, evidence name, signals and
sources. The page re-checks the JSON every 60 seconds (paused in a hidden
tab) and re-renders in place only when `generated_at` changed, keeping
expanded wells and the search term; new measurements themselves arrive in
the 30-minute Action cadence. The list is a sortable table (clickable
column headers: well, depth A, P_escape, trend Δ, signals, domains,
confidence, verdict; default depth descending, active sort marked) with an
expandable investigate row per well. Clicking a well's name opens its
detail subpage as a hash route (`live/#well/<concept_id>`, shareable deep
link, browser back works) with all investigate details and a large trend
sparkline; if the well is absent from a newer measurement the detail page
says so honestly (with its last measured point from history) instead of
showing substitute data. Sort order, expanded wells, search and filter
survive the periodic refresh, including on the detail page.

wellwatch is an intervention tool, not just a display — its simulations show
what happens in the field when you intervene in its topology. Every well shows its
recommended intervention (e.g. depth cap `A_max`) prominently in the list
and on the detail page, and the detail page carries an intervention
simulation — sliders for depth cap, pull θ and pause fraction recompute
`P_escape` before/after with the identical Kramers formula and model
parameters (`model` + per-well `width` in the snapshot) the measurement
used. It is labelled as a model of the field, never as a measurement, and
the measured values stay untouched. On desktop the live page is a HUD
(sonar and trends side by side, dense table below); on mobile it stacks.

GitHub Pages is static, so the measurement itself runs in a GitHub
Action every 30 minutes (`scripts/mide_measure.py`) and commits fresh
JSON. If a measurement fails, the previous real measurement stays
visible with its timestamp — no substitute data is ever generated.

## One-time setup (decision needed)

The MiDe engine lives in the private `MiDePrivate` repository and is
deliberately **not** vendored into this public repo without an explicit
decision. Two options:

- **A — engine stays private (recommended):** create a fine-grained
  personal access token with read-only *Contents* access to
  `CGutt-hub/MiDePrivate`, store it as repository secret
  `MIDE_PRIVATE_TOKEN` in `CGutt-hub/5ha99y`, then copy the workflow
  file to `.github/workflows/mide-live.yml`.
- **B — vendor the engine publicly:** copy
  `simulation/mide_simulation.py`, `mechanics.json` and `features.json`
  to `tools/mide/` in this repo (this publishes the simulation code;
  the paper stays private) and remove the private-checkout step from
  the workflow.

Actions minutes: this repo is public, so standard runners are free and
unlimited; a 30-minute cadence costs nothing.

Frame metrics above the list (escape-velocity perspective, formulas
disclosed on the page, `hazard` block in the snapshot): **hazard load**
`H = Σ max(0, ε − P_escape)` over all wells, plus red/yellow/green counts,
min `P_escape` vs ε and the share of signals in too-deep wells; and
**lethargy** `L = ½·(signal share in too-deep wells) + ½·(1 − min P_escape)`.
Both are proxy/model indices, not behavioural measurements. Hazard load
trends over the accumulated history; lethargy trends from the point signal
shares started being recorded per measurement (older points are gaps).
Each well shows its hazard/lethargy contribution, and the intervention
simulation shows H and L before/after.
