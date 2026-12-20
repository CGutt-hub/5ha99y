#!/usr/bin/env python3
"""wellwatch live measurement for the 5ha99y website.

Runs the MiDe engine once, writes a JSON snapshot for the website
(static/wellwatch/data/latest.json) and appends the measurement to the
accumulated history (static/wellwatch/data/history.json) so the website can
show well depth trends over time.

The snapshot contains ALL wells found (no top-N cut), each with the
investigate-level detail the live page expands: member signals with
source, link, trust tier and assignment evidence hits, channels/domains,
indicators and their components, echo/dominance statistics, the semantic
reading with uncertainty and alternatives, the health note, and the
well's own depth trend (delta vs. its previous measurement plus the
depth series from history.json for a mini sparkline).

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
SERIES_CAP = 100    # depth points per well embedded for the sparkline
# |delta depth| at or below this counts as "stable" rather than
# deepening/flattening (depth bands are typically wider than this).
TREND_EPS = 0.05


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


def slim_member(m: dict) -> dict:
    """One feeding signal, with its assignment evidence."""
    assignment = m.get("assignment") or {}
    # Dedupe evidence hits by term, keep the strongest weight.
    hits = {}
    for h in assignment.get("hits") or []:
        term = str(h.get("term") or "").strip()
        if not term:
            continue
        weight = h.get("weight")
        if term not in hits or (weight or 0) > (hits[term].get("weight") or 0):
            hits[term] = {"term": term, "weight": weight,
                          "kind": h.get("kind")}
    return {
        "title": m.get("title"),
        "channel": m.get("channel"),
        "domain": m.get("domain"),
        "url": m.get("url"),
        "trust_tier": m.get("trust_tier"),
        "language": m.get("language"),
        "region": m.get("region"),
        "source_type": m.get("source_type"),
        "stratum": m.get("stratum"),
        "echo": bool(m.get("echo")),
        "attention_norm": m.get("attention_norm"),
        "assignment_strength": assignment.get("strength"),
        "assignment_uncertainty": assignment.get("uncertainty"),
        "hits": sorted(hits.values(),
                       key=lambda h: -(h.get("weight") or 0)),
    }


def slim_row(r: dict) -> dict:
    keys = ["concept_id", "evidence_name", "description",
            "semantic_interpretation", "semantic_uncertainty",
            "semantic_basis",
            "depth", "depth_low", "depth_high",
            "p_escape", "p_escape_low", "p_escape_high", "too_deep",
            "verdict", "epsilon",
            "confidence", "n_items", "origins", "share_of_signals",
            "channels", "strata", "indicators", "indicator_components",
            "echo_ratio", "dominance", "effective_members", "breadth",
            "label_uncertainty", "mean_assignment_strength", "width",
            "assignment_uncertainty", "gate", "barrier",
            "intervention", "health_notes", "reason"]
    out = {k: r.get(k) for k in keys}
    alts = r.get("semantic_alternatives") or []
    out["semantic_alternative"] = alts[0]["concept"] if alts else None
    out["semantic_alternatives"] = [
        {"concept": a.get("concept"), "score": a.get("score")}
        for a in alts if isinstance(a, dict)]
    if out.get("width") is None:
        # digest_rows does not export the Gaussian width; the engine sets
        # it deterministically from the echo ratio for every well kind:
        # width = 0.20 * (1.2 - 0.55 * echo_ratio). Exported so the
        # website's intervention simulation runs the identical Kramers
        # formula instead of approximating it.
        out["width"] = round(0.20 * (1.2 - 0.55 * (r.get("echo_ratio") or 0.0)), 4)
    out["members"] = [slim_member(m) for m in (r.get("members") or [])]
    return out


def well_key(r: dict) -> str:
    return r.get("concept_id") or r.get("evidence_name") or "well"


def load_history(history_path: Path) -> list:
    if history_path.exists():
        try:
            history = json.loads(history_path.read_text(encoding="utf-8"))
            return history if isinstance(history, list) else []
        except json.JSONDecodeError:
            return []
    return []


def attach_trends(rows: list, history: list, now: str) -> None:
    """Per-well trend vs. its previous measurement in history.json.

    Adds `trend` = {label: deepening|flattening|stable|new,
    delta_depth, previous_depth, previous_at, series: [{t, depth,
    p_escape}, ...]} where the series ends with the current point.
    Wells are matched by concept_id; a well absent from all previous
    measurements is honestly "new" (no invented baseline).
    """
    for r in rows:
        key = well_key(r)
        series = []
        for point in history:
            w = (point.get("wells") or {}).get(key)
            if w and isinstance(w.get("depth"), (int, float)):
                series.append({"t": point.get("t"), "depth": w["depth"],
                               "p_escape": w.get("p_escape")})
        previous = series[-1] if series else None
        series.append({"t": now, "depth": r["depth"],
                       "p_escape": r["p_escape"]})
        if previous is None:
            delta, label = None, "new"
        else:
            delta = round(r["depth"] - previous["depth"], 3)
            label = ("deepening" if delta > TREND_EPS else
                     "flattening" if delta < -TREND_EPS else "stable")
        r["trend"] = {
            "label": label,
            "delta_depth": delta,
            "previous_depth": previous["depth"] if previous else None,
            "previous_at": previous["t"] if previous else None,
            "n_points": len(series),
            "series": series[-SERIES_CAP:],
        }


def main() -> int:
    engine_dir = find_engine()
    sys.path.insert(0, str(engine_dir))
    os.chdir(engine_dir)  # engine loads mechanics.json/features.json relatively
    import mide_simulation as mide  # noqa: E402

    wells, info, method = mide.build_wells_with_methodology(mide.parse_scope("global"))
    params = mide.Params()
    rows = mide.digest_rows(wells, params)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    history_path = DATA_DIR / "history.json"
    history = load_history(history_path)

    slim = [slim_row(r) for r in rows]  # all wells, no top-N cut
    attach_trends(slim, history, now)

    # Frame metrics (proxy/model indices, formulas disclosed on the page):
    #   hazard load H = sum over wells of max(0, epsilon - P_escape)
    #   lethargy    L = 0.5 * (share of signals in too-deep wells)
    #                 + 0.5 * (1 - min P_escape)
    eps = params.epsilon
    too_deep = [r for r in slim if r["too_deep"]]
    signal_share_too_deep = round(
        sum(r.get("share_of_signals") or 0.0 for r in too_deep), 4)
    min_p_escape = min((r["p_escape"] for r in slim), default=None)
    hazard = {
        "epsilon": eps,
        "n_red": sum(1 for r in slim if r.get("verdict") == "red"),
        "n_yellow": sum(1 for r in slim if r.get("verdict") == "yellow"),
        "n_green": sum(1 for r in slim if r.get("verdict") == "green"),
        "min_p_escape": min_p_escape,
        "signal_share_too_deep": signal_share_too_deep,
        "hazard_load": round(sum(max(0.0, eps - r["p_escape"])
                                 for r in slim), 4),
        "lethargy": (round(0.5 * signal_share_too_deep
                           + 0.5 * (1.0 - min_p_escape), 4)
                     if min_p_escape is not None else None),
        "formula": "hazard load = sum max(0, epsilon - P_escape); "
                   "lethargy = 0.5*signal share in too-deep wells "
                   "+ 0.5*(1 - min P_escape). Proxy/model indices, "
                   "not behavioural measurements.",
    }

    snapshot = {
        "generated_at": now,
        "engine_version": mide.VERSION,
        "n_wells": len(slim),
        # Model parameters of this measurement, so the website's
        # intervention simulation runs the identical Kramers formula.
        "model": {"theta": params.theta, "sigma": params.sigma,
                  "horizon": params.horizon, "epsilon": params.epsilon,
                  "pause_fraction": params.pause_fraction},
        "source_info": info,
        "methodology": {
            "note": method.get("note") or method.get("summary") or "",
            "honesty": "Depth is a proxy from visible incentive-mechanic "
                       "signals, not a behavioural measurement. "
                       "Uncertainty bands are heuristics.",
            "trend": "Per-well delta vs. the previous measurement of the "
                     "same concept_id in history.json; |delta| <= "
                     f"{TREND_EPS} counts as stable. Series are real "
                     "measurement points, gaps stay gaps.",
        },
        "hazard": hazard,
        "wells": slim,
    }

    (DATA_DIR / "latest.json").write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8")

    history.append({
        "t": now,
        "wells": {well_key(r): {
            "depth": r["depth"], "p_escape": r["p_escape"],
            "label": r.get("semantic_interpretation") or r["evidence_name"],
            "share_of_signals": r.get("share_of_signals"),
            "too_deep": r.get("too_deep"), "verdict": r.get("verdict"),
        } for r in rows},
    })
    history = history[-HISTORY_CAP:]
    history_path.write_text(
        json.dumps(history, ensure_ascii=False), encoding="utf-8")

    print(f"MiDe measurement {now}: {len(rows)} wells, "
          f"history points: {len(history)}")
    for r in slim:
        trend = r["trend"]
        delta = (f" Δ{trend['delta_depth']:+.2f}" if trend["delta_depth"] is not None
                 else " (new)")
        print(f"  A={r['depth']:.2f} P_escape={r['p_escape']:.1%} "
              f"{trend['label']}{delta} "
              f"{r.get('semantic_interpretation') or r['evidence_name']} "
              f"[{len(r['members'])} signals]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
