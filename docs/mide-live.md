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
