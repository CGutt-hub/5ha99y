#!/usr/bin/env python3
"""wellwatch live measurement for the 5ha99y website.

Runs the MiDe engine once, writes a slim JSON snapshot for the website
(static/wellwatch/data/latest.json) and appends the measurement to the
accumulated history (static/wellwatch/data/history.json) so the website can
show well depth trends over time.

The engine itself is NOT part of this public repository. It is located
via, in order:
  1. $MIDE_ENGINE_DIR
  2. .mide-engine/simulation   (checked out by the GitHub Action with a
                                 fine-grained token, see docs/mide-live.md)
  3. tools/mide                (only if the engine is ever vendored
                                 publicly by explicit decision)

No fake data: if the engine is missing or the live fetch fails, this
script exits non-zero and leaves the previous JSON untouched, so the
website keeps showing the last real measurement with its timestamp.
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "static" / "wellwatch" / "data"
HISTORY_CAP = 1000  # ~20 days at a 30-minute cadence


def find_engine() -> Path:
    candidates = []
    env = os.environ.get("MIDE_ENGINE_DIR")
    if env:
        candidates.append(Path(env))
    candidates += [ROOT / ".mide-engine" / "simulation", ROOT / "tools" / "mide"]
    for cand in candidates:
        if (cand / "mide_simulation.py").exists():
            return cand
    raise SystemExit(
        "MiDe engine not found. Set MIDE_ENGINE_DIR or check out the "
        "private MiDePrivate repo to .mide-engine (see docs/mide-live.md). "
        "Refusing to invent measurement data.")


def slim_row(r: dict) -> dict:
    keys = ["concept_id", "evidence_name", "semantic_interpretation",
            "semantic_uncertainty", "depth", "depth_low", "depth_high",
            "p_escape", "p_escape_low", "p_escape_high", "too_deep",
            "confidence", "n_items", "origins", "share_of_signals",
            "intervention", "health_notes", "reason"]
    out = {k: r.get(k) for k in keys}
    alts = r.get("semantic_alternatives") or []
    out["semantic_alternative"] = alts[0]["concept"] if alts else None
    return out


def main() -> int:
    engine_dir = find_engine()
    sys.path.insert(0, str(engine_dir))
    os.chdir(engine_dir)  # engine loads mechanics.json/features.json relatively
    import mide_simulation as mide  # noqa: E402

    wells, info, method = mide.build_wells_with_methodology(mide.parse_scope("global"))
    rows = mide.digest_rows(wells, mide.Params())
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    snapshot = {
        "generated_at": now,
        "engine_version": mide.VERSION,
        "source_info": info,
        "methodology": {
            "note": method.get("note") or method.get("summary") or "",
            "honesty": "Depth is a proxy from visible incentive-mechanic "
                       "signals, not a behavioural measurement. "
                       "Uncertainty bands are heuristics.",
        },
        "wells": [slim_row(r) for r in rows],
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "latest.json").write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8")

    history_path = DATA_DIR / "history.json"
    history = []
    if history_path.exists():
        try:
            history = json.loads(history_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            history = []
    history.append({
        "t": now,
        "wells": {r["concept_id"]: {
            "depth": r["depth"], "p_escape": r["p_escape"],
            "label": r.get("semantic_interpretation") or r["evidence_name"],
        } for r in rows},
    })
    history = history[-HISTORY_CAP:]
    history_path.write_text(
        json.dumps(history, ensure_ascii=False), encoding="utf-8")

    print(f"MiDe measurement {now}: {len(rows)} wells, "
          f"history points: {len(history)}")
    for r in rows:
        print(f"  A={r['depth']:.2f} P_escape={r['p_escape']:.1%} "
              f"{r.get('semantic_interpretation') or r['evidence_name']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
