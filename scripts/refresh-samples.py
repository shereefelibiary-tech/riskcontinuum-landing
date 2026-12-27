#!/usr/bin/env python3
"""Regenerate every other engine sample on the site from the app's engine.

Usage: python scripts/refresh-samples.py /absolute/path/to/rcckm-nextjs-preview [--check]

Writes the generated blocks (<!-- samples:name -->) of index.html and how-it-works.html:
  walkthrough     what was recognized, the note and the plan options for the 58-year-old test chart
  sample notes    four demo patients
  next steps      the 52-year-old's action list
  signal score    two demo patients
  trends          a Showcase patient's dated results
  events          every event on one chart, for three Showcase patients
  added checks    one engine line from each of five Showcase patients
Numbers and statuses are never typed by hand; EVENT_CASES and LIBRARY_CASES hold plain wording. --check writes nothing and exits 1 when the site differs from the engine.
"""
from __future__ import annotations

import argparse
import contextlib
import html
import io
from itertools import combinations
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
WALK = "api/tests/fixtures/ckm3_g3a_a2_full_prevent.txt"
WALK_DATE = "2026-11-01"
NOTES = [  # demo case, meta line, labs shown (label, field, unit), flagged labels
    ("healthy_low_risk_prevention", "34F · non-smoker · clean prevention visit"),
    ("prediabetes_insulin_resistance", "52F · gestational diabetes history"),
    ("cac_1_99_plaque_present", "62F · treated hypertension · CAC 38 (82nd percentile)"),
    ("high_intensity_add_on_discussion", "67M · on rosuvastatin 20 mg · CAC 420 · Lp(a) 210"),
]
LABS = {"healthy_low_risk_prevention": ["a1c", "ldl_c", "apob", "bp", "egfr", "bmi"],
        "prediabetes_insulin_resistance": ["a1c", "ldl_c", "apob", "triglycerides", "bp", "bmi"],
        "cac_1_99_plaque_present": ["a1c", "ldl_c", "apob", "bp", "lp_a_value", "cac"],
        "high_intensity_add_on_discussion": ["ldl_c", "apob", "lp_a_value", "cac", "bp", "a1c"]}
LAB_NAMES = {"a1c": ("A1c", " %"), "ldl_c": ("LDL-C", " mg/dL"), "apob": ("ApoB", " mg/dL"), "triglycerides": ("TG", " mg/dL"),
             "egfr": ("eGFR", ""), "bmi": ("BMI", ""), "lp_a_value": ("Lp(a)", " nmol/L"), "cac": ("CAC", "")}
SCORES = [("prediabetes_insulin_resistance", "52F"), ("high_intensity_add_on_discussion", "67M")]
# Patients by event: what one value says alone, and what the whole chart says (owner, 2026-12-27).
# Each case lists the chart and engine text it was written from; the script stops if any of it is gone.
EVENT_CASES = [
    ("Heart attack and stroke", "teresa-vance", "Chest CT, no pneumonia", "Coronary calcium",
     "Mild coronary artery calcification is on the same report. Plaque is present, so a 10-year risk of 2% should not delay treatment. A moderate-intensity statin is reasonable.",
     [r"No pneumonia or nodule\. Mild coronary artery calcification is present", r"10y 2\.4% \(Low\)", "plaque present; a low risk estimate should not delay treatment", "Moderate-intensity statin reasonable"]),
    ("Heart attack and stroke", "nora-bellamy", "LDL-C 146", "Father\u2019s MI at 47",
     "LDL-C has run 138 to 146 for ten years. The family history sits in a 2016 note. Lp(a) is the next test.",
     [r"2016-04-12 .*lip=138/", r"2026-09-22 .*lip=146/", "Father had a heart attack at 47", "Father MI age 47", r"Data to clarify: Lp\(a\)"]),
    ("Heart attack and stroke", "marisol-quintero", "Lp(a) 188. Now what?", "LDL-C under 100",
     "PREVENT doesn\u2019t include Lp(a). A moderate-intensity statin is reasonable, with an LDL-C goal under 100. Offer first-degree relatives a one-time Lp(a) test.",
     [r"Lp\(a\) 188 nmol/L is inherited: offer first-degree relatives a one-time Lp\(a\) test", r"Moderate-intensity statin reasonable\. LDL-C 136\. If treatment is selected: LDL-C goal <100"]),
    ("Heart attack and stroke", "robert-lindqvist", "LDL-C 132", "CAC score 0",
     "10-year risk is 3.5%. With a calcium score of 0, the statin can wait.",
     [r"10y 3\.5% \(Borderline\)", "CAC 0", r"Defer statin therapy\. LDL-C 132"]),
    ("Heart attack and stroke", "renee-colbert", "BP 126/78", "A1c 6.2%, in 2024",
     "Two years ago, in the prediabetes range, with no repeat on the chart. Recheck A1c and add a first UACR.",
     [r"2024-10-08 .*a1c=6\.2", r"2026-11-03 bp=126/78 wt=179(?!.*a1c)", r"Data to clarify: A1c \(last 10/2024\), UACR"]),
    ("Kidney failure", "omar-haddix", "On BP medication since 2019", "No UACR yet",
     "Creatinine is 1.03, but kidney risk can\u2019t be assessed without the urine test. UACR is next.",
     [r"2019-03-12.*amlodipine", r"cr=1\.03", "UACR not measured", "Kidney risk assessment incomplete", "Data to clarify: UACR"]),
    ("Cancer", "dale-hutchins", "Quit smoking in 2017", "Low-dose CT",
     "At 62, 32 pack-years qualify for lung cancer screening. No low-dose CT is on the chart.",
     [r"Quit date: 2017", r"Pack years: 32", "Lung screening not checked here \\(smoking history qualifies, USPSTF 2021\\)"]),
    ("Fracture and falls", "ruth-abramson", "7.5 mg of prednisone", "T-score \u22122.6",
     "Four years ago it was \u22121.9. Now it is osteoporosis, with a 4% chance of a hip fracture in 10 years. Consider treatment.",
     [r"7\.5 mg", r"(?i)osteoporosis, T -2\.6 \(Left Femoral Neck\)", r"T-score -1\.9", r"FRAX major 22\.4%, hip 4\.1%", "Consider osteoporosis treatment"]),
    ("Liver disease", "kevin-moriarty", "ALT 38, normal", "FIB-4 1.95",
     "AST, ALT and platelets are each in range. With age added, they point to a check for fibrosis. Elastography or an Enhanced Liver Fibrosis (ELF) blood test is next.",
     [r"\b38\b", r"\b172\b", r"FIB-4 1\.95 \u2192 elastography/ELF"]),
    ("Aortic aneurysm", "george-whitaker", "Quit smoking in 2012", "One ultrasound",
     "At 73, his smoking history qualifies him for one-time AAA screening. No ultrasound is on the chart, so ask.",
     [r"2012", r"No aortic ultrasound in this record; ask whether one was done"]),
]
# Needs the imaging follow-up module (app pull request 479): publish only once that is live. Checked whenever the app
# given has the module (first run 2026-12-27).
IMAGING_CASES = [
    ("Incidental findings", "paula-reyes", "CT for a kidney stone", "Follow-up overdue",
     "The November 2025 report also describes a 1.8 cm left adrenal nodule and asks for a repeat CT in 12 months. No repeat is on the chart.",
     "Adrenal nodule 1.8 cm, left; CT abdomen/pelvis 11/2025. Report asks for follow-up in 12 months, was due 11/2026."),
]
# The case list: everyday visits first, then more complex ones (owner, 2026-12-27). Same guard as EVENT_CASES.
LIBRARY_CASES = [
    ("Everyday visits", [
        ("joyce-freeman", "Annual physical", "All in range",
         "BP 112/70, LDL-C 94 and A1c 5.1%. No medication indicated.",
         [r"bp=112/70 wt=142 lip=94/", r"a1c=5\.1", "No lipid-lowering medication indicated", "No glycemic action", "Continue routine BP surveillance"]),
        ("carol-nakamura", "High BP in the office", "154/90, home 121/75",
         "Possible white-coat effect. Confirm before starting BP medication.",
         [r"Home average 121/75: possible white-coat effect; confirm before starting BP medication\. Current BP 154/90"]),
        ("jerome-washington", "Diabetes follow-up", "A1c 9.8% to 6.4%",
         "UACR went from 186 to 24, with 52 lb of weight loss since 2023. Diabetes is at goal.",
         [r"2023-02-14 bp=150/92 wt=274 .*a1c=9\.8 .*uacr=186", r"2026-10-29 .*wt=222 .*a1c=6\.4 .*uacr=24", "Diabetes at goal"]),
    ]),
    ("More complex visits", [
        ("denise-carter", "BP still high on four medications", "Potassium 3.2",
         "Not yet screened for primary aldosteronism.",
         [r"k=3\.2", r"(?i)apparent treatment-resistant hypertension", r"(?i)aldosterone/renin"]),
        ("harold-jennings", "Advanced kidney disease", "eGFR 53 to 24",
         "Heavy albuminuria and potassium 5.4. Each kidney medication needs a safety check.",
         [r"eGFR 24", r"k=5\.4", "A3"]),
        ("walter-beck", "Too many medications?", "A1c 5.9% on glipizide",
         "Also on aspirin after a GI bleed. Consider deprescribing.",
         [r"A1c 5\.9%", r"(?i)glipizide", r"(?i)aspirin", r"(?i)GI bleed|gastrointestinal bleed|upper GI"]),
    ]),
]
TREND_PATIENT = "luis-herrera"
CHECKS = [("kevin-moriarty", "FIB-4"), ("harold-jennings", "→ nephrology"), ("denise-carter", "ldosterone/renin"),
          ("gary-novak", "possible pre-HF"), ("linda-kowalski", "CHA2DS2")]


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def clean_note(note: str) -> str:
    return re.sub(r"\n+Risk Continuum [^\n]*\| Build [^\n]*$", "", note.strip())  # version footer


def marked(note: str) -> str:
    """The app's bold run-ins, as [k]…[/k]."""
    note = re.sub(r"^(Risk Continuum™|[A-Z][A-Za-z ()0-9-]*:)$", r"[k]\1[/k]", note, flags=re.M)
    note = re.sub(r"^(PREVENT(?: ASCVD)?:)", r"[k]\1[/k]", note, flags=re.M)
    return re.sub(r"^- ([A-Z][A-Za-z ]*:)", r"- [k]\1[/k]", note, flags=re.M)


STANDARD = {"1": "No signals found", "2A": "One early signal", "2B": "Several early signals", "3A": "High long-term risk", "3B": "Actionable drivers",
            "3C": "Compounding drivers", "4": "Plaque present", "5": "Advanced plaque or disease"}


def level_name(continuum: dict, note: str) -> str:
    level = continuum["current_label"]
    return f"{level} · {STANDARD[level.removeprefix('Level ')]}"


def engine(app: Path) -> dict:
    sys.path.insert(0, str(app))
    from api import worksheet_api as wa
    from api.headless_worksheet import WorksheetSession
    from api.sessions import parse_into_session
    from api.simulate import plan_discussed_text, simulate
    from tools import showcase
    from tools.clinical_snapshots import _demo_session
    from ui.demo_case_gallery import build_demo_patient

    out: dict = {}
    reports, patients = {}, {}
    for case, _ in NOTES:
        reports[case], patients[case] = wa.assess(_demo_session(case)), build_demo_patient(case)

    out["patients"] = []
    for i, (case, meta) in enumerate(NOTES):
        r, p = reports[case], patients[case]
        labs = []
        for f in LABS[case]:
            if f == "bp":
                labs.append(["BP", f"{p.sbp:g}/{p.dbp:g}" + (" · treated" if getattr(p, "bp_treated", False) else "")])
                continue
            name, unit = LAB_NAMES[f]
            value = getattr(p, f, None)
            if value is None and f == "lp_a_value":
                value = getattr(p, "lp_a", None)
            assert value is not None, (case, f)
            labs.append([name, f"{value:g}{unit}"])
        c = r["continuum"]
        out["patients"].append({"name": "Patient " + "ABCD"[i], "meta": meta, "labs": labs, "label": level_name(c, r["emr_note"]), "sub": next(t["context"] for t in c["tiles"] if t["active"]),
                                "note": marked(clean_note(r["emr_note"])), "review": [d["label"] for d in r["diagnoses"]["review"]]})

    out["rss"] = []
    for case, who in SCORES:
        r = reports[case]["rss"]
        out["rss"].append({"name": f"{who} · {reports[case]['continuum']['current_label']}", "score": round(r["score"]), "label": r["score_label"],
                           "items": [{"label": c["label"], "tag": c["value_label"], "pts": round(c["points"]), "color": c["color"]} for c in r["contributors"]]})
        assert sum(x["pts"] for x in out["rss"][-1]["items"]) == out["rss"][-1]["score"]

    out["actions"] = []
    for a in reports["prediabetes_insulin_resistance"]["actions"]:
        why = a.get("why") or {}
        rec = (why.get("recommendations") or [{}])[0]
        out["actions"].append({"label": a["label"], "headline": a["headline"], "supporting": a["supporting"],
                               "why": " · ".join(b["text"] for b in why.get("because") or []),
                               "cite": f"{rec['short']} {rec['label']}" if rec else ""})

    # Showcase patients: the current visit, run as the public page runs it.
    sys.path.insert(0, str(Path(__file__).parent))
    from site_cases import SITE_RECORDS
    from tools.showcase.record import age_on

    def visit(pid: str) -> tuple:
        record = SITE_RECORDS.get(pid) or showcase.get(pid)
        on = record.visits.strip().splitlines()[-1].split()[0]
        session = WorksheetSession()
        result = showcase.run_visit(record, on, session)
        return record, on, result

    record, on, _ = visit(TREND_PATIENT)
    session = WorksheetSession()
    showcase.run_visit(record, on, session)
    trends = wa.assess(session)["trends"]
    catalog = {p["id"]: p for p in json.loads((app / "web/lib/showcase-catalog.json").read_text(encoding="utf-8"))}
    out["trend"] = {"id": TREND_PATIENT, "who": f"{catalog[TREND_PATIENT]['name']}, {catalog[TREND_PATIENT]['age']}", "headline": catalog[TREND_PATIENT]["headline"],
                    "series": trends}

    for t in trends:
        assert t["points"], t["key"]
    out["library_size"] = len(catalog)

    out["checks"] = []
    for pid, needle in CHECKS:
        record, on, _ = visit(pid)
        session = WorksheetSession()
        showcase.run_visit(record, on, session)
        note = wa.assess(session)["emr_note"]
        line = next(x for x in note.splitlines() if x.startswith("- ") and needle in x)
        domain, body = line[2:].split(": ", 1)
        part = [s for s in re.split(r"(?<=\.) (?=[A-Za-z])", body) if needle in s][-1]
        out["checks"].append({"id": pid, "name": catalog[pid]["name"], "age": catalog[pid]["age"], "sex": catalog[pid]["sex"],
                              "domain": domain, "tag": part.rstrip(".")})

    # One case per event, then the case list
    def case(pid: str, needles: list[str], where: str) -> dict:
        record, on, _ = visit(pid)
        res = showcase.run_visit(record, on, WorksheetSession())
        acts = [a for m in ("bone", "cancer", "liver", "aorta") for a in res["modules"][m]["surfaces"]["actions"]]
        seen = "\n".join([showcase.chart_text(record, on), res["report"]["emr_note"], record.visits, str(record.stories), str(record.smoking), str(record.meds)]
                         + [f"{a['headline']}. {a['supporting']}" for a in acts])
        for needle in needles:
            if not re.search(needle, seen):
                raise SystemExit(f"{pid}, {where}: {needle!r} is no longer in the chart or the engine's output. Reword the case.")
        return {"id": pid, "name": record.name, "age": age_on(record.born, on), "opens": pid in catalog}

    out["events"] = [case(pid, needles, event) | {"event": event, "alone": alone, "whole": whole, "said": said}
                     for event, pid, alone, whole, said, needles in EVENT_CASES]
    for event, pid, alone, whole, said, line in IMAGING_CASES:
        record, on, _ = visit(pid)
        if (app / "api/imaging_api.py").exists():
            from datetime import date
            from api.imaging_api import imaging
            res = showcase.run_visit(record, on, WorksheetSession())
            if line not in imaging(res["chart"], date.fromisoformat(on), patient=res["session"].last[0])["surfaces"]["note"]:
                raise SystemExit(f"{pid}, {event}: the imaging module no longer says {line!r}. Reword IMAGING_CASES.")
        out["events"].append({"id": pid, "name": record.name, "age": age_on(record.born, on), "opens": False, "event": event, "alone": alone, "whole": whole, "said": said})
    out["library"] = [(group, [case(pid, needles, reason) | {"reason": reason, "big": big, "said": said} for pid, reason, big, said, needles in rows])
                      for group, rows in LIBRARY_CASES]

    # Walkthrough
    session = WorksheetSession()
    session.state["input_assessment_date"] = WALK_DATE
    parse_into_session(session, (app / WALK).read_text(encoding="utf-8"))
    wa.inputs_changed(session)
    report = wa.assess(session)
    sim = simulate(session, {})
    now = sim["now"]
    levers = {l["id"]: l for l in sim["levers"]}
    choices = []
    for o in sim["options"]:
        if o.get("clinician_only") or (o["lane"] == "kidney" and o["id"] == "sglt2_kidney"):
            continue
        patch = levers[o["lever_id"]]["patch"] if o.get("lever_id") in levers else {f"opt_{o['id']}": True}
        fewer = o["fewer_per_100"]
        title = levers[o["lever_id"]]["title"] if o.get("lever_id") in levers else o["name"]
        choices.append({"id": o["id"], "lane": o["lane"], "title": title, "fewer": round(fewer), "patch": patch,
                        "lower": round((1 - o["effect"]["point"]) * 100) if o["lane"] == "kidney" else None})
    curve = [c for c in choices if c["lane"] in ("ascvd", "hf")]
    combos = {}
    for n in range(1, len(curve) + 1):
        for picked in combinations(curve, n):
            patch: dict = {}
            for c in picked:
                patch.update(c["patch"])
            res = simulate(session, patch)
            hf = res.get("hf") or {}
            combos["+".join(c["id"] for c in picked)] = {
                "r10": res["plan"]["ascvd_10y"], "r30": res["plan"]["ascvd_30y"], "hf": hf.get("risk_10y") or now["hf_10y"],
                "note": plan_discussed_text(res, patch).replace("Risk Reduction Discussed", "").strip(": \n").replace("\n- ", " ").replace("\n", " ").removeprefix("- ")}
    for c in choices:
        c.pop("patch")
    bp = levers.get("bp") or {}
    out["walk"] = {"now": {"r10": now["ascvd_10y"], "r30": now["ascvd_30y"], "hf": now["hf_10y"]}, "options": choices, "combos": combos,
                   "bp_withheld": bp.get("withheld") or "", "note": clean_note(report["emr_note"]),
                   "drivers": re.search(r"^Risk Drivers:\n(.*)$", report["emr_note"], re.M).group(1).split(" | "),
                   "review": [d["label"] for d in report["diagnoses"]["review"]],
                   "accepted": [d["label"] for d in report["diagnoses"]["accepted"]], "level": report["continuum"]["current_label"]}
    return out


def compact(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def pct(v: float) -> str:
    return f"{v:.1f}%"


def blocks(d: dict) -> dict[str, dict[str, str]]:
    """The generated HTML, by page and block name."""
    w = d["walk"]
    now = w["now"]
    drivers = [re.sub(r" \(dated.*\)$", "", x) for x in w["drivers"]]
    lines = w["note"].split("\n")
    note = (f'<div class="wt-note-head"><span>Clinical report &middot; EMR plain text</span><button type="button" class="wt-copy" data-copy="{html.escape(w["note"])}">Copy</button></div>'
            '<pre class="wt-note" tabindex="0" aria-label="Clinical note">' + "".join(f'<span class="ln" style="--i:{i}">{esc(x) or "&nbsp;"}</span>' for i, x in enumerate(lines)) + "</pre>")
    default = ["diet", "intensify", "bp_hf", "sglt2"]
    start = w["combos"]["+".join(default)]
    levers = ""
    i = 0

    def alone(o: dict) -> str:
        key = "r10" if o["lane"] == "ascvd" else "hf"
        return f"{pct(now[key])} &rarr; {pct(w['combos'][o['id']][key])}"

    for lane, head in (("ascvd", "Heart attack or stroke &middot; next 10 years"), ("hf", "Heart failure &middot; next 10 years")):
        rows = ""
        for o in (o for o in w["options"] if o["lane"] == lane):
            rows += (f'<button type="button" class="wt-lever pick" style="--i:{i}" data-id="{o["id"]}" aria-pressed="true"><span class="wt-box" aria-hidden="true"></span>'
                     f'<span class="wt-lt"><b>{esc(o["title"])}</b><span>{alone(o)}</span></span></button>')
            i += 1
        levers += f'<p class="wt-lane">{head}</p><div class="wt-levers">{rows}</div>'
    kidney = " ".join(f'{esc(o["title"])}: {o["lower"]}% lower.' for o in w["options"] if o["lane"] == "kidney")
    plan = (f'<div class="wt-sim-head">Try a plan <span class="wt-hint">Tap to combine</span></div>{levers}'
            f'<p class="wt-key"><b>Kidney failure, next 5 years.</b> {kidney}</p>'
            '<div class="wt-sim-out">'
            f'<div><small>Heart attack or stroke, 10 yr</small><b><s>{pct(now["r10"])}</s> &rarr; <span class="wt-t10">{pct(start["r10"])}</span></b></div>'
            f'<div><small>Heart failure, 10 yr</small><b><s>{pct(now["hf"])}</s> &rarr; <span class="wt-thf">{pct(start["hf"])}</span></b></div></div>'
            '<a class="wt-btn ghost wt-show" href="/how-it-works#patient-view">Show patient &rarr;</a>'
            f'<div class="wt-plan-note"><small>Added to the note &middot; Risk Reduction Discussed</small><p class="wt-plan-line">{esc(start["note"])}</p></div>'
            f'<script type="application/json" id="wt-combos">{compact({"order": default, "now": now, "combos": w["combos"]})}</script>')
    acts = ""
    for n, a in enumerate(d["actions"], 1):
        sup = f'<span>{esc(a["supporting"])}</span>' if a["supporting"] else ""
        pop = (f'<div class="ap-pop" id="ap-pop" role="note"><small>Why this step</small>{esc(a["why"])}<div class="src"><span>{esc(a["cite"])}</span></div></div>') if n == 1 else ""
        acts += (f'\n          <li class="ap-row"{" id=" + chr(34) + "ap-focus" + chr(34) if n == 1 else ""}><span class="ap-n">{n}</span><span class="ap-dom">{esc(a["label"])}</span>'
                 f'<span class="ap-act"><b>{esc(a["headline"])}</b>{sup}</span>{pop}</li>')
    checks = "".join(f'\n      <div class="ck-line"><a href="https://app.riskcontinuum.health/try?case={c["id"]}">{esc(c["name"])}, {c["age"]}</a><b>{esc(c["domain"])}:</b> <span class="ck-tag">{esc(c["tag"])}</span></div>' for c in d["checks"])
    cases = ""
    last = ""
    for p in d["events"]:
        who = f'{esc(p["name"])}, {p["age"]}'
        if p["opens"]:
            who = f'<a href="https://app.riskcontinuum.health/try?case={p["id"]}">{who}</a>'
        head, last = "" if p["event"] == last else f'<h3>{esc(p["event"])}</h3>', p["event"]
        cases += (f'\n      <li{"" if head else " class=" + chr(34) + "rv-more" + chr(34)}>{head}<p class="rv-who">{who}</p>'
                  f'<p class="rv-pair"><span class="rv-alone">{esc(p["alone"])}</span> <b class="rv-whole">{esc(p["whole"])}</b></p><p class="rv-said">{esc(p["said"])}</p></li>')
    lib = ""
    for group, rows in d["library"]:
        lib += f'\n      <h4>{esc(group)}</h4>\n      <ul>'
        for p in rows:
            lib += (f'\n        <li><a href="https://app.riskcontinuum.health/try?case={p["id"]}"><span class="lib-why">{esc(p["reason"])}</span>'
                    f'<b class="lib-big">{esc(p["big"])}</b><span class="lib-story">{esc(p["said"])}</span><span class="lib-who">{esc(p["name"])}, {p["age"]}</span></a></li>')
        lib += "\n      </ul>"
    return {
        "index.html": {
            "events": f'<ul class="rv">{cases}\n    </ul>\n      ',
            "walk-drivers": "".join(f"<li>{esc(x)}</li>" for x in drivers),
            "walk-note": note, "walk-plan": plan, "library": lib,
            "trend-data": f'<script type="application/json" id="trend-data">{compact(d["trend"])}</script>',
        },
        "how-it-works.html": {
            "actions": acts, "checks": checks,
            "samples-data": f'<script type="application/json" id="samples-data">{compact({"patients": d["patients"], "rss": d["rss"]})}</script>',
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("app", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with contextlib.redirect_stdout(io.StringIO()):
        data = engine(args.app.resolve())
    stale = []
    for page, parts in blocks(data).items():
        path = ROOT / page
        text = path.read_text(encoding="utf-8")
        for name, value in parts.items():
            pattern = re.compile(rf"(<!-- samples:{name} -->)(.*?)(<!-- /samples:{name} -->)", re.S)
            found = pattern.findall(text)
            if len(found) != 1:
                raise SystemExit(f"{page} must hold exactly one samples:{name} block.")
            if found[0][1] != value:
                stale.append(f"{page}: {name}")
            text = pattern.sub(lambda m: m.group(1) + value + m.group(3), text)
        if not args.check:
            path.write_text(text, encoding="utf-8")
    if args.check and stale:
        raise SystemExit("Differs from the engine: " + ", ".join(stale))
    print("Matches the engine." if not stale else "Updated: " + ", ".join(stale))


if __name__ == "__main__":
    main()
