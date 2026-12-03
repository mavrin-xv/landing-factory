#!/usr/bin/env python3
"""Weighted CRO score for one landing page, from 12 dimensions a reviewer scored 0 to 10.

Usage:
  python3 cro_score.py <cro-scores.json> [--weights weights.json] [--config canon.json]

--config reads the "cro_score" object of a canon file (templates/canon.example.json holds the
defaults): weights, gate (dimension names), gate_share, grades (letter: minimum total), stage
(dimension: fix-order stage). --weights beats the config; the config beats the built-in defaults.

cro-scores.json (template: templates/cro-scores.json):
{
  "page": "index.html", "page_job": "cold",
  "scores": {"headline": 7, "above_fold": 6, "cta": 8, "message_match": 5, "proof": 4, "persuasion": 6,
             "copy": 7, "objections": 6, "trust": 7, "form": 8, "mobile": 9, "speed": 9},
  "notes":  {"message_match": "the ad says 'first bag free', the page never says it"}
}

Points = score / 10 x weight. Default weights (sum 100): headline 18, cta 15, above_fold 12,
message_match 12, proof 10, persuasion 8, copy 8, objections 5, trust 5, form 4, mobile 2, speed 1.
They are a starting rubric, not a measurement; pass --weights to use your own.

Hard gate: the first five (headline, above_fold, cta, message_match, proof) carry 67 of 100 points.
If they earn under 60% of those points the verdict is BLOCK whatever the total: polish below the fold
does not save a page whose first screen fails. Grades: A 85+, B 75+, C 65+, D 50+, F below.
The fix list orders dimensions by points lost, inside the fix order: page job, headline, section
choice, proof placement, friction, polish.
Exit 1 on BLOCK or grade D/F. Standard library only.
"""
import argparse, json, sys

WEIGHTS = {"headline": 18, "cta": 15, "above_fold": 12, "message_match": 12, "proof": 10, "persuasion": 8,
           "copy": 8, "objections": 5, "trust": 5, "form": 4, "mobile": 2, "speed": 1}
GATE = ["headline", "above_fold", "cta", "message_match", "proof"]
STAGE = {"headline": "2 headline", "message_match": "2 headline", "above_fold": "3 section choice",
         "persuasion": "3 section choice", "objections": "3 section choice", "proof": "4 proof placement",
         "trust": "4 proof placement", "cta": "5 friction", "form": "5 friction", "copy": "6 polish",
         "mobile": "6 polish", "speed": "6 polish"}
GRADES = {"A": 85, "B": 75, "C": 65, "D": 50}
GATE_SHARE = 0.6


def load_config(path, section):
    """Optional JSON config (templates/canon.example.json). Returns the script's section, or {}."""
    if not path:
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        sys.exit(f"config: cannot read {path}: {e}")
    sec = data.get(section, {}) if isinstance(data, dict) else None
    if not isinstance(sec, dict):
        sys.exit(f"config: {path} must be a JSON object with an object under \"{section}\"")
    return sec


def grade(t, grades=GRADES):
    for letter, floor in sorted(grades.items(), key=lambda x: -x[1]):
        if t >= floor:
            return letter
    return "F"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scores"); ap.add_argument("--weights")
    ap.add_argument("--config", help="canon JSON; its \"cro_score\" object overrides weights, gate and grades")
    a = ap.parse_args()
    cfg = load_config(a.config, "cro_score")
    d = json.load(open(a.scores, encoding="utf-8"))
    w = dict(WEIGHTS)
    if isinstance(cfg.get("weights"), dict):
        w = {k: v for k, v in cfg["weights"].items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    GATE = cfg["gate"] if isinstance(cfg.get("gate"), list) else globals()["GATE"]
    share = float(cfg.get("gate_share", GATE_SHARE))
    grades = cfg["grades"] if isinstance(cfg.get("grades"), dict) and cfg["grades"] else GRADES
    STAGE = dict(globals()["STAGE"], **(cfg["stage"] if isinstance(cfg.get("stage"), dict) else {}))
    if a.weights:
        w.update(json.load(open(a.weights, encoding="utf-8")))
    GATE = [k for k in GATE if k in w]
    if not GATE:
        sys.exit("gate: no gate dimension is in the weights")
    s, notes = d.get("scores", {}), d.get("notes", {})
    missing = [k for k in w if k not in s]
    if missing:
        sys.exit(f"missing dimensions: {missing}")
    bad = [k for k in w if not (isinstance(s[k], (int, float)) and 0 <= s[k] <= 10)]
    if bad:
        sys.exit(f"scores must be 0..10: {bad}")
    wsum = sum(w.values())
    pts = {k: s[k] / 10 * w[k] * 100 / wsum for k in w}
    total = sum(pts.values())
    gmax = sum(w[k] for k in GATE) * 100 / wsum
    gpts = sum(pts[k] for k in GATE)
    blocked = gpts < share * gmax
    print(f"CRO audit: {d.get('page', '?')} (page job: {d.get('page_job', '?')})")
    print(f"  {'dimension':<14}{'score':>6}{'weight':>8}{'points':>8}  note")
    for k in sorted(w, key=lambda k: -w[k]):
        print(f"  {k:<14}{s[k]:>6}{w[k]:>8}{pts[k]:>8.1f}  {notes.get(k, '')}")
    print(f"  first-screen gate: {gpts:.1f} of {gmax:.0f} ({gpts / gmax:.0%}, needs {share:.0%})")
    g = grade(total, grades)
    verdict = "BLOCK" if blocked else g
    print(f"  total {total:.1f} of 100, grade {g}, verdict {verdict}")
    lost = sorted(((w[k] * 100 / wsum - pts[k], k) for k in w), reverse=True)
    lost = [(x, k) for x, k in lost if x > 0.05]
    print("fix list (fix order stage, then points lost):")
    for i, (x, k) in enumerate(sorted(lost, key=lambda t: (STAGE.get(t[1], "6 polish"), -t[0]))[:6], 1):
        print(f"  {i}. [{STAGE.get(k, '6 polish')}] {k}: {x:.1f} points lost. {notes.get(k, '')}".rstrip())
    sys.exit(1 if blocked or g in ("D", "F") else 0)


if __name__ == "__main__":
    main()
