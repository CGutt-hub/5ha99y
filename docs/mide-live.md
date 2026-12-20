# wellwatch live on this website

`/wellwatch/live/` shows the latest MiDe measurement (sonar, ranking, health
notes) and the depth trend of every well over time. Data lives in
`static/wellwatch/data/latest.json` (latest measurement) and
`static/wellwatch/data/history.json` (accumulated trend points, one per
measurement, gaps stay gaps).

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
