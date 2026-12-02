#!/usr/bin/env python3
"""Regenerate the home page's hero curve from the app's engine.

Usage: python scripts/refresh-hero.py /absolute/path/to/rcckm-nextjs-preview

Runs the engine for the app's "CKD with albuminuria" demo patient (synthetic),
the way the app's Try a plan does: today's PREVENT ASCVD risk at 10 and 30
years, and the plan with the two levers the hero names (blood pressure to goal,
start a statin). Rewrites the <figure class="hero-curve"> block in index.html:
both SVGs (desktop and phone), their data-g geometry for the animation, the
aria-labels and the caption. Nothing is typed by hand.
"""
from __future__ import annotations

import argparse
from decimal import ROUND_HALF_UP, Decimal
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CASE = "ckd_albuminuria"
LEVERS = ("bp", "statin")
ASSESSMENT_DATE = "2026-11-01"


def engine_values(app: Path) -> dict:
    sys.path.insert(0, str(app))
    from api import worksheet_api as wa
    from api.headless_worksheet import WorksheetSession
    from api.simulate import simulate
    from ui.demo_case_gallery import build_demo_patient

    session = WorksheetSession()
    session.state["input_assessment_date"] = ASSESSMENT_DATE
    wa.load_demo(session, CASE)
    wa.assess(session)
    sim = simulate(session, {})
    levers = {lever["id"]: lever for lever in sim["levers"]}
    missing = [lever_id for lever_id in LEVERS if lever_id not in levers]
    if missing:
        raise SystemExit(f"Engine no longer offers {missing} for {CASE}; pick the hero again.")
    patch: dict = {}
    for lever_id in LEVERS:
        patch.update(levers[lever_id]["patch"])
    plan = simulate(session, patch)["plan"]
    patient = build_demo_patient(CASE)
    return {
        "age": int(patient.age),
        "t10": sim["now"]["ascvd_10y"],
        "t30": sim["now"]["ascvd_30y"],
        "p10": plan["ascvd_10y"],
        "p30": plan["ascvd_30y"],
    }


def whole(value: float) -> int:
    """Half-up, like the app's whole-person counts (modules/risk_change.py)."""
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def n(value: float) -> str:
    return f"{value:.1f}"


def seg(g: dict, y1: float, y2: float) -> str:
    """The same curve the page's animation draws (index.html, hero script)."""
    a1 = g["x0"] + (g["xm"] - g["x0"]) * 0.4
    a2 = g["x0"] + (g["xm"] - g["x0"]) * 0.72
    c = y1 + (g["base"] - y1) * 0.35
    a3, c3 = 2 * g["xm"] - a2, 2 * y1 - c
    a4 = g["x1"] - (g["x1"] - g["xm"]) * 0.33
    c4 = y2 + (y1 - y2) * 0.45
    return (f"M{g['x0']} {g['base']} C {n(a1)} {g['base']}, {n(a2)} {n(c)}, {g['xm']} {n(y1)} "
            f"C {n(a3)} {n(c3)}, {n(a4)} {n(c4)}, {g['x1']} {n(y2)}")


def reverse(g: dict, y1: float, y2: float) -> str:
    a1 = g["x0"] + (g["xm"] - g["x0"]) * 0.4
    a2 = g["x0"] + (g["xm"] - g["x0"]) * 0.72
    c = y1 + (g["base"] - y1) * 0.35
    a3, c3 = 2 * g["xm"] - a2, 2 * y1 - c
    a4 = g["x1"] - (g["x1"] - g["xm"]) * 0.33
    c4 = y2 + (y1 - y2) * 0.45
    return (f"C {n(a4)} {n(c4)}, {n(a3)} {n(c3)}, {g['xm']} {n(y1)} "
            f"C {n(a2)} {n(c)}, {n(a1)} {g['base']}, {g['x0']} {g['base']}")


LAYOUTS = {
    # class, viewBox, frame, label offsets and font sizes, matching the page's existing design.
    "hc-d": dict(view="0 0 1080 450", x0=40, x1=860, base=400, top=70, ax_y=34, ax_size=14,
                 tick_y=426, tick_size=16, val_dx=22, val_dy=18.2, lbl_dy=41.2, val_size=52, lbl_size=17,
                 today_w=7, plan_w=8, today_r=10, plan_r=11),
    "hc-m": dict(view="0 0 360 340", x0=6, x1=262, base=300, top=58, ax_y=22, ax_size=11,
                 tick_y=323, tick_size=13, val_dx=12, val_dy=11.9, lbl_dy=30.9, val_size=34, lbl_size=13,
                 today_w=5, plan_w=6, today_r=7, plan_r=8),
}


def svg(cls: str, v: dict, aria: str) -> str:
    L = LAYOUTS[cls]
    x0, x1, base, top = L["x0"], L["x1"], L["base"], L["top"]
    xm = round(x0 + (x1 - x0) / 3, 1)  # age + 10 of a 30-year span
    y = lambda risk: round(base - (base - top) * risk / v["t30"], 1)  # today's 30-year risk is the top line
    g = {"x0": x0, "x1": x1, "xm": xm, "base": base, "top": top,
         "t1": y(v["t10"]), "t2": y(v["t30"]), "p1": y(v["p10"]), "p2": y(v["p30"])}
    today, plan = seg(g, g["t1"], g["t2"]), seg(g, g["p1"], g["p2"])
    gap = f"{today} L{x1} {n(g['p2'])} {reverse(g, g['p1'], g['p2'])} Z"
    data_g = json.dumps(g).replace('"', "&quot;")
    vx = x1 + L["val_dx"]
    return f"""      <svg class="{cls}" viewBox="{L['view']}" data-g="{data_g}" role="img" aria-label="{aria}">
        <text class="hc-ax" x="{x0}" y="{L['ax_y']}" style="font-size:{L['ax_size']}px">Chance of a heart attack or stroke</text>
        <line class="hc-grid" x1="{x0}" y1="{top}" x2="{x1}" y2="{top}"/>
        <line class="hc-axis" x1="{x0}" y1="{base}" x2="{x1}" y2="{base}"/>
        <path class="hc-gap" d="{gap}"/>
        <path class="hc-today" d="{today}" style="stroke-width:{L['today_w']}"/>
        <path class="hc-plan" d="{plan}" style="stroke-width:{L['plan_w']}"/>
        <circle cx="{x1}" cy="{n(g['t2'])}" r="{L['today_r']}" fill="#861327"/>
        <circle class="hc-pd" cx="{x1}" cy="{n(g['p2'])}" r="{L['plan_r']}" fill="#1E7148"/>
        <text class="hc-val r" x="{vx}" y="{n(g['t2'] + L['val_dy'])}" style="font-size:{L['val_size']}px">{whole(v['t30'])}%</text>
        <text class="hc-lbl r" x="{vx}" y="{n(g['t2'] + L['lbl_dy'])}" style="font-size:{L['lbl_size']}px">today&rsquo;s path</text>
        <g class="hc-pl"><text class="hc-val g" x="{vx}" y="{n(g['p2'] + L['val_dy'])}" style="font-size:{L['val_size']}px">{whole(v['p30'])}%</text><text class="hc-lbl g" x="{vx}" y="{n(g['p2'] + L['lbl_dy'])}" style="font-size:{L['lbl_size']}px">with the plan</text></g>
        <text class="hc-tick" x="{x0}" y="{L['tick_y']}" style="font-size:{L['tick_size']}px">Age {v['age']} &middot; today</text>
        <text class="hc-tick" x="{x1}" y="{L['tick_y']}" text-anchor="end" style="font-size:{L['tick_size']}px">Age {v['age'] + 30}</text>
      </svg>"""


def figure(v: dict) -> str:
    now, plan = whole(v["t30"]), whole(v["p30"])
    fewer = now - plan
    aria = (f"Example patient, age {v['age']}, with treated high blood pressure and protein in his urine: modeled "
            f"chance of a heart attack or stroke by age {v['age'] + 30} is {now}% on today's path and {plan}% "
            "with blood pressure at goal and a statin, if treatment is kept up.")
    caption = (f"A {v['age']}-year-old with treated high blood pressure and protein in his urine. Bring his blood "
               f"pressure to goal and start a statin: in the model, about {fewer} fewer in 100 people like him "
               "have a heart attack or stroke over 30 years, if treatment is kept up.")
    gradient = ('      <svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>'
                '<linearGradient id="hc-gap" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1E7148" '
                'stop-opacity=".32"/><stop offset="1" stop-color="#1E7148" stop-opacity=".08"/></linearGradient>'
                '</defs></svg>')
    return "\n".join([
        '    <figure class="hero-curve">',
        f"      <!-- Generated by scripts/refresh-hero.py from the RCCKM engine ({CASE}: {', '.join(LEVERS)}). Do not edit by hand. -->",
        gradient,
        svg("hc-d", v, aria),
        svg("hc-m", v, aria),
        f'      <figcaption class="hc-cap">{caption}</figcaption>',
        "    </figure>",
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("app", type=Path, help="path to an rcckm-nextjs-preview checkout")
    args = parser.parse_args()
    values = engine_values(args.app.resolve())
    page = ROOT / "index.html"
    text = page.read_text(encoding="utf-8")
    pattern = re.compile(r'    <figure class="hero-curve">.*?</figure>', re.S)
    if len(pattern.findall(text)) != 1:
        raise SystemExit("Expected exactly one hero-curve figure in index.html.")
    page.write_text(pattern.sub(lambda _m: figure(values), text, count=1), encoding="utf-8")
    print(json.dumps(values))


if __name__ == "__main__":
    main()
