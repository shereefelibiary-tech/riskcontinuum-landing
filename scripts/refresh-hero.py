#!/usr/bin/env python3
"""Regenerate the home page hero's data from the app's engine.

Usage: python scripts/refresh-hero.py /absolute/path/to/rcckm-nextjs-preview

Runs the engine for the app's "CKD with albuminuria" demo patient (synthetic),
the way the app's Try a plan does: today's PREVENT ASCVD risk at 10 and 30
years, then the plan with each combination of the two options the hero offers
(blood pressure to goal, start a statin). Also takes his guideline steps with
their citations from the action list, and the people-per-100 counts the app
shows. Rewrites the <script id="hero-data"> block and the no-script summary in
index.html. Nothing is typed by hand.
"""
from __future__ import annotations

import argparse
import contextlib
import html
import io
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CASE = "ckd_albuminuria"
LEVERS = ("bp", "statin")
COMBOS = {"none": (), "bp": ("bp",), "statin": ("statin",), "both": ("bp", "statin")}
ASSESSMENT_DATE = "2026-11-01"
# The guideline steps the hero ticks off, by action domain, in this order.
STEP_DOMAINS = ("blood_pressure", "lipid_lowering", "kidney_protection", "plaque_cac")


def engine_values(app: Path) -> dict:
    sys.path.insert(0, str(app))
    from api import worksheet_api as wa
    from api.headless_worksheet import WorksheetSession
    from api.simulate import simulate
    from ui.demo_case_gallery import build_demo_patient

    with contextlib.redirect_stdout(io.StringIO()):
        session = WorksheetSession()
        session.state["input_assessment_date"] = ASSESSMENT_DATE
        wa.load_demo(session, CASE)
        assessed = wa.assess(session)
        base = simulate(session, {})
    levers = {lever["id"]: lever for lever in base["levers"]}
    missing = [lever_id for lever_id in LEVERS if lever_id not in levers]
    if missing:
        raise SystemExit(f"Engine no longer offers {missing} for {CASE}; pick the hero again.")
    options = {o["id"]: o for o in base["options"] if o["id"] in LEVERS}

    states = {}
    for key, combo in COMBOS.items():
        patch: dict = {}
        for lever_id in combo:
            patch.update(levers[lever_id]["patch"])
        with contextlib.redirect_stdout(io.StringIO()):
            sim = simulate(session, patch) if combo else base
        plan = sim["plan"] if combo else sim["now"]
        people = (sim.get("people_per_100") or {}).get("ascvd_30y") or {}
        rng = (sim.get("people_per_100_range") or {}).get("ascvd_30y") or {}
        states[key] = {
            "r10": plan["ascvd_10y"], "r30": plan["ascvd_30y"], "cat10": plan.get("category"),
            "now100": people.get("now"), "plan100": people.get("plan") if combo else people.get("now"),
            "fewer": people.get("fewer", 0) if combo else 0,
            "fewer_lo": (rng.get("worst") or {}).get("fewer") if combo else 0,
            "fewer_hi": (rng.get("best") or {}).get("fewer") if combo else 0,
        }
    # Today's whole-person count from a plan run (people_per_100 is only filled when a plan is applied).
    states["none"]["now100"] = states["none"]["plan100"] = states["both"]["now100"]

    steps = []
    actions = {a["domain_id"]: a for a in assessed["actions"]}
    for domain in STEP_DOMAINS:
        action = actions.get(domain)
        if not action:
            continue
        recs = (action.get("why") or {}).get("recommendations") or []
        rec = recs[0] if recs else {}
        steps.append({
            "label": action.get("label"), "headline": action["headline"],
            "cite": f"{rec.get('short', '')} {rec.get('label', '')}".strip(), "grade": rec.get("grade", ""),
        })

    patient = build_demo_patient(CASE)
    return {
        "case": CASE, "assessment_date": ASSESSMENT_DATE, "age": int(patient.age),
        "facts": {
            "bp": f"{int(patient.sbp)}/{int(patient.dbp)}", "uacr": round(float(patient.uacr)),
            "ldl": round(float(patient.ldl_c)), "egfr": round(float(patient.egfr)),
        },
        "options": [
            {"id": lever_id, "clinician": options[lever_id]["title"], "patient": options[lever_id]["name"]}
            for lever_id in LEVERS
        ],
        "states": states,
        "steps": steps,
    }


def noscript_summary(v: dict) -> str:
    now, both = v["states"]["none"], v["states"]["both"]
    return (f"A {v['age']}-year-old with treated high blood pressure and protein in his urine: in the model, "
            f"{now['now100']} in 100 people like him have a heart attack or stroke over 30 years on today&rsquo;s path, "
            f"and {both['plan100']} in 100 with blood pressure at goal and a statin, if treatment is kept up.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("app", type=Path, help="Path to a checkout of rcckm-nextjs-preview")
    args = parser.parse_args()
    values = engine_values(args.app.resolve())
    page = ROOT / "index.html"
    text = page.read_text(encoding="utf-8")
    data = json.dumps(values, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    # The "generated by" comment sits just above this block in index.html; JSON cannot hold a comment.
    block = '<script type="application/json" id="hero-data">' + data + "</script>"
    text, count = re.subn(r'<script type="application/json" id="hero-data">.*?</script>', lambda _: block, text, flags=re.S)
    if count != 1:
        raise SystemExit("index.html must hold exactly one hero-data block.")
    text, count = re.subn(r'(<p class="hx-noscript">).*?(</p>)', lambda m: m.group(1) + noscript_summary(values) + m.group(2), text, flags=re.S)
    if count != 1:
        raise SystemExit("index.html must hold exactly one hx-noscript paragraph.")
    page.write_text(text, encoding="utf-8")
    print(json.dumps({k: values[k] for k in ("age", "facts")}), json.dumps(values["states"]["both"]))


if __name__ == "__main__":
    main()
