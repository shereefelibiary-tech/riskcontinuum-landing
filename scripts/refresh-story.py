#!/usr/bin/env python3
"""Regenerate the homepage's large visuals from the app's engine.

Usage: python scripts/refresh-story.py /absolute/path/to/rcckm-nextjs-preview [--check]
Needs the app's API requirements (fastapi). Writes one block of index.html, <!-- samples:story-data -->:
  panel   every made-up patient in the app's clinical snapshots: age, PREVENT 10- and 30-year risk,
          and how the engine marked the cholesterol, blood pressure and kidney steps (the opening's curves, the panel view)
  chart   one Showcase patient's chart text, with the lines each event was read from
  ehr     for the film: the card the CDS Hooks service returns for one Showcase patient, today and at the visit before,
          its signal contributors, the diagnosis considerations from its note, the draft orders, and PREVENT with a statin and systolic BP at 120
  day     for the film: the schedule, each patient with CKM stage and 10-year risk
  ct      for the film: one site patient's chest CT report
Nothing is typed by hand. READS pairs a chart line with the event it informs; the script stops if a line is gone.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CHART_PATIENT, EHR_PATIENT, CT_PATIENT = "george-whitaker", "luis-herrera", "teresa-vance"
DAY = ("carol-nakamura", "luis-herrera", "george-whitaker", "joyce-freeman")  # the film's schedule
STATE = {"action": 2, "consider": 1}
READS = [  # regex for one chart line, the event it informs, in chart order
    (r"Packs/day: .*Pack years: 36", "Aortic aneurysm"),
    (r"07/08/26\t130/74", "Heart failure"),
    (r"\tLDL\t82\t07/08/2026", "Heart attack and stroke"),
    (r"\tLABGLOM\t72\t07/08/2026", "Kidney failure"),
    (r"\tALBCREAT\t13\t07/08/2026", "Kidney failure"),
    (r"History of left hip fracture, fragility", "Fracture and falls"),
    (r"Colonoscopy 06/19/2018", "Cancer"),
    (r"HEPCAB\tNonreactive", "Liver disease"),
]


def panel(app: Path) -> list[list]:
    rows = []
    for path in sorted((app / "tests/clinical_outputs").glob("c500-*__primary.txt")):
        text = path.read_text(encoding="utf-8")

        def num(key: str) -> float:
            m = re.search(rf"^{key}: ([\d.]+)", text, re.M)
            return round(float(m[1]), 1) if m else 0

        age = int(re.search(r"^## patient_age\n: (\d+)", text, re.M)[1])
        states = dict(zip(re.findall(r'^\[\d+\]\.domain_id: "(\w+)"', text, re.M), re.findall(r'^\[\d+\]\.state: "(\w+)"', text, re.M)))
        cats = ["low", "borderline", "intermediate", "high"]
        cat = re.search(r'^category: "(\w+)"', text, re.M)
        rows.append([age, num("ascvd_10y"), num("ascvd_30y"), cats.index(cat[1]) + 1 if cat and cat[1] in cats else 0]
                    + [STATE.get(states.get(d, ""), 0) for d in ("lipid_lowering", "blood_pressure", "kidney_protection")])
    return rows


def story(app: Path) -> dict:
    sys.path.insert(0, str(app))
    from api.cds_hooks import build_card
    from api.headless_worksheet import WorksheetSession
    from api.simulate import simulate
    from modules.actions.cart import build_prevention_cart
    from tools import showcase

    def visit(pid: str, back: int = 1) -> tuple:
        record = showcase.get(pid)
        on = record.visits.strip().splitlines()[-back].split()[0]
        return record, on, showcase.run_visit(record, on, WorksheetSession())

    record, on, _ = visit(CHART_PATIENT)
    lines = [x.rstrip() for x in showcase.chart_text(record, on).splitlines() if x.strip()]
    reads = []
    for pattern, event in READS:
        at = [i for i, x in enumerate(lines) if re.search(pattern, x)]
        if not at:
            raise SystemExit(f"{CHART_PATIENT}: {pattern!r} is no longer in the chart. Reword READS.")
        reads.append([at[0], event])
    if reads != sorted(reads):
        raise SystemExit("READS must follow the chart's order.")

    record, on, res = visit(EHR_PATIENT)
    patient, result = res["session"].last[:2]
    card = build_card(result, res["report"], "")
    actions = {a["label"]: a["headline"] for a in res["report"]["actions"]}
    cart = build_prevention_cart(patient, result, modules={m: res["modules"].get(m) for m in ("bone", "cancer", "aorta", "liver")})
    base = simulate(res["session"], {})
    patch = {lever["id"]: lever["patch"] for lever in base["levers"]}
    both = simulate(res["session"], {**patch["statin"], **patch["bp"]})["plan"]
    now = base["now"]
    _, before_on, before = visit(EHR_PATIENT, 2)
    before_card = build_card(before["session"].last[1], before["report"], "")

    day = []
    for pid in DAY:
        who, _, seen = visit(pid)
        who_patient, who_result = seen["session"].last[:2]
        said = build_card(who_result, seen["report"], "")["summary"]
        stage, r10 = re.search(r"CKM stage (\w+)", said), re.search(r"10-yr ASCVD ([\d.]+%)", said)
        day.append([who.name, seen["report"]["patient_age"], stage[1] if stage else "", r10[1] if r10 else "", seen["report"]["prevent"].get("category") or ""])

    sys.path.insert(0, str(Path(__file__).parent))
    from site_cases import SITE_RECORDS
    ct = next(e[2] for e in SITE_RECORDS[CT_PATIENT].events if e[1] == "imaging")
    return {
        "panel": panel(app),
        "chart": {"who": record_name(showcase, CHART_PATIENT), "lines": lines, "reads": reads},
        "ehr": {"summary": card["summary"].removeprefix("Risk Continuum: "), "level": re.search(r"\*\*(.+?)\*\*", card["detail"])[1],
                "lines": [[k, actions[k]] for k in re.findall(r"^- ([^:]+):", card["detail"], re.M)],
                "draft": [[c["title"], c["group"], bool(c.get("preselected"))] for c in cart["candidates"]],
                "drivers": [c["value_label"] for c in res["report"]["rss"]["contributors"]], "diagnoses": note(res, "Diagnosis Considerations"),
                "on": on, "before": {"on": before_on, "summary": before_card["summary"].removeprefix("Risk Continuum: ")},
                "r10": [now["ascvd_10y"], both["ascvd_10y"]], "r30": [now["ascvd_30y"], both["ascvd_30y"]]},
        "ct": ct, "day": day,
    }


def note(res: dict, title: str) -> list[str]:
    """One pipe-separated line of the clinical note, without the dated qualifiers in parentheses."""
    line = re.search(rf"^{title}:\n(.*)$", res["report"]["emr_note"], re.M)[1]
    return [re.sub(r" \(dated.*\)$", "", x) for x in line.split(" | ")]


def record_name(showcase, pid: str) -> str:
    return showcase.get(pid).name


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("app", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with contextlib.redirect_stdout(io.StringIO()):
        data = story(args.app.resolve())
    page = ROOT / "index.html"
    text = page.read_text(encoding="utf-8")
    block = '<script type="application/json" id="story-data">' + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>"
    new, count = re.subn(r"(<!-- samples:story-data -->).*?(<!-- /samples:story-data -->)", lambda m: m[1] + block + m[2], text, flags=re.S)
    if count != 1:
        raise SystemExit("index.html must hold exactly one samples:story-data block.")
    if args.check:
        if new != text:
            raise SystemExit("Differs from the engine: index.html: story-data")
        print("Matches the engine.")
        return
    page.write_text(new, encoding="utf-8")
    print(f"{len(data['panel'])} patients, {len(data['chart']['lines'])} chart lines,", json.dumps(data["ehr"], ensure_ascii=False))


if __name__ == "__main__":
    main()
