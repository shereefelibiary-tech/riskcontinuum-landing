#!/usr/bin/env python3
"""Regenerate the hero data on the home and health systems pages from the app's engine.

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
    return (f"A {v['age']}-year-old with treated high blood pressure and protein in the urine: in the model, "
            f"the risk of a heart attack or stroke over 30 years is {now['now100']}% on today&rsquo;s path, "
            f"and {both['plan100']}% with blood pressure at goal and a statin, if treatment is kept up.")


def today_curve(v: dict) -> str:
    """Today's path as shipped in the HTML, so the graph is never blank. Same geometry as landing.js."""
    s, x0, x1, base, top = v["states"]["none"], 56, 590, 372, 76
    xm, y1, y2 = x0 + (x1 - x0) / 3, base - (base - top) * s["r10"] / s["r30"], top
    a1, a2, c = x0 + (xm - x0) * .4, x0 + (xm - x0) * .72, y1 + (base - y1) * .35
    a4, c4 = x1 - (x1 - xm) * .33, y2 + (y1 - y2) * .45
    path = f"M{x0} {base} C {a1:.1f} {base}, {a2:.1f} {c:.1f}, {xm:.1f} {y1:.1f} C {2 * xm - a2:.1f} {2 * y1 - c:.1f}, {a4:.1f} {c4:.1f}, {x1} {y2}"
    return (f'<line class="axis" x1="{x0}" y1="{base}" x2="{x1}" y2="{base}"/><text class="tick" x="{x0}" y="{base + 30}">Age {v["age"]}, today</text>'
            f'<text class="tick" x="{x1}" y="{base + 30}" text-anchor="end">Age {v["age"] + 30}</text><path class="today" d="{path}"/>'
            f'<circle cx="{x1}" cy="{y2}" r="9" fill="#861327"/><text class="val r" x="{x1 + 20}" y="{y2 + 15}">{s["now100"]}%</text>'
            f'<text class="lbl r" x="{x1 + 22}" y="{y2 + 38}">today&rsquo;s path</text>')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("app", type=Path, help="Path to a checkout of rcckm-nextjs-preview")
    args = parser.parse_args()
    values = engine_values(args.app.resolve())
    # The health systems page shows the same patient, after a guess.
    for name in ("index.html", "health-systems.html"):
        page = ROOT / name
        text = page.read_text(encoding="utf-8")
        data = json.dumps(values, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        # The "generated by" comment sits just above this block in index.html; JSON cannot hold a comment.
        block = '<script type="application/json" id="hero-data">' + data + "</script>"
        text, count = re.subn(r'<script type="application/json" id="hero-data">.*?</script>', lambda _: block, text, flags=re.S)
        if count != 1:
            raise SystemExit(f"{name} must hold exactly one hero-data block.")
        text, count = re.subn(r'(<p class="hx-noscript">).*?(</p>)', lambda m: m.group(1) + noscript_summary(values) + m.group(2), text, flags=re.S)
        if count != 1:
            raise SystemExit(f"{name} must hold exactly one hx-noscript paragraph.")
        if name == "index.html":  # the homepage draws its curve from hero-data
            page.write_text(text, encoding="utf-8")
            continue
        text, count = re.subn(r'(<svg id="hx-curve"[^>]*>).*?(</svg>)', lambda m: m.group(1) + today_curve(values) + m.group(2), text, flags=re.S)
        if count != 1:
            raise SystemExit(f"{name} must hold exactly one hx-curve graph.")
        page.write_text(text, encoding="utf-8")
    f = values["facts"]
    intro = f"BP {f['bp']}, LDL-C {f['ldl']}, eGFR {f['egfr']}"
    if intro not in text or f"A {values['age']}-year-old man " not in text:
        raise SystemExit("The guess on health-systems.html no longer describes this patient.")
    print(json.dumps({k: values[k] for k in ("age", "facts")}), json.dumps(values["states"]["both"]))


if __name__ == "__main__":
    main()
