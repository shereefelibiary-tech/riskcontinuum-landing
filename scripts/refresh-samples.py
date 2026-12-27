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
Numbers and statuses are never typed by hand; EVENT_WORDS and LIBRARY_WORDS hold plain wording. --check writes nothing and exits 1 when the site differs from the engine.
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
EVENT_PATIENTS = ["luis-herrera", "helen-okafor", "ruth-abramson", "george-whitaker"]  # two in midlife, two older (owner, 2026-12-27)
# Plain wording for the site. Each line sits beside the engine line it was written from; the script stops if that line changes.
EVENT_WORDS = {
    'luis-herrera': ('Type 2 diabetes. UACR is 148, up from 14 six years ago.', [
        ('High-intensity statin recommended. Intensify antihypertensive therapy; home average 137/84 confirms',
         'High-intensity statin recommended. Intensify BP medication; home BP averages 137/84.'),
        ('Lower blood pressure: 11% to 6%',
         'Lowering systolic BP to 120 brings this down to about 6%.'),
        ('SGLT2i recommended unless contraindicated',
         'SGLT2 inhibitor recommended unless contraindicated.'),
        ('',
         ''),
        ('Colorectal screening due. Last FIT 10/2023; repeat was due 10/2024 (every year)',
         'Colorectal screening is due. Last FIT was October 2023.'),
        ('FIB-4 1.16: low risk of advanced fibrosis',
         'FIB-4 1.16, low risk of advanced fibrosis.'),
        ('',
         ''),
    ]),
    'helen-okafor': ('Rheumatoid arthritis, early menopause, prior preeclampsia, and breast arterial calcification on a mammogram.', [
        ('Moderate-intensity statin reasonable. Home average 131/80: lifestyle 3-6 months, then medication if it stays ≥130/80',
         'Moderate-intensity statin is reasonable. Home BP averages 131/80: lifestyle first, then medication if it stays at 130/80 or above.'),
        ('Lower blood pressure: 2% to 1%',
         'Lowering systolic BP to 120 brings this down to about 1%.'),
        ('Stable',
         'eGFR and UACR stable.'),
        ('Assess fracture risk. Under 65 with fracture risk factors (rheumatoid arthritis): assess fracture risk with a clinical tool such as FRAX; screen with DEXA if increased',
         'Rheumatoid arthritis is a risk factor before 65. Assess with FRAX, then DEXA if risk is increased.'),
        ('No cancer screening due. Breast up to date, next 6/2028; Colorectal up to date, next 6/2029',
         'Mammogram and colorectal screening up to date.'),
        ('FIB-4 0.87: low risk of advanced fibrosis',
         'FIB-4 0.87, low risk of advanced fibrosis.'),
        ('',
         ''),
    ]),
    'ruth-abramson': ('On prednisone for polymyalgia rheumatica for a year. Glucose and BP are up, and bone density is down.', [
        ('Moderate-intensity statin recommended. Start antihypertensive therapy; home average 137/82 confirms',
         "Moderate-intensity statin recommended. Start BP medication; home BP averages 137/82."),
        ('Lower blood pressure: 6% to 3%',
         'Lowering systolic BP to 120 brings this down to about 3%.'),
        ('Stable',
         'eGFR and UACR stable.'),
        ('Consider osteoporosis treatment. Osteoporosis, T -2.6 (Left Femoral Neck); FRAX major 22.4%, hip 4.1%',
         'Osteoporosis on DEXA, T‑score −2.6. Consider treatment.'),
        ('Breast up to date, next 8/2027; Colorectal up to date, next 1/2028. Dense breast tissue (category C)',
         'Mammogram and colonoscopy up to date. Dense breast tissue.'),
        ('No liver action',
         'No action needed.'),
        ('',
         ''),
    ]),
    'george-whitaker': ("Hip fracture two years ago. No DEXA on the chart.", [
        ('Confirm BP; optimize current therapy if persistent',
         "Confirm BP and optimize treatment if it stays elevated."),
        ('Lower blood pressure: 13% to 9%',
         'Lowering systolic BP to 120 brings this down to about 9%.'),
        ('Stable',
         'eGFR and UACR stable.'),
        ('Hip or spine fracture on record: confirm, then discuss treatment. A fragility hip or spine fracture is an indication for treatment on its own',
         "Confirm it was a fragility fracture, then discuss osteoporosis treatment."),
        ('Colorectal up to date, next 6/2028. Lung screening not checked here (smoking history qualifies, USPSTF 2021)',
         "Colonoscopy up to date, next June 2028. Smoking history qualifies for lung screening."),
        ('FIB-4 1.55: low risk of advanced fibrosis',
         'FIB-4 1.55, low risk of advanced fibrosis.'),
        ('No aortic ultrasound in this record; ask whether one was done',
         "No AAA ultrasound on the chart. Ask whether one was done."),
    ]),
}
LIBRARY_WORDS = {
    'walter-beck': "On aspirin after a GI bleed, and A1c 5.9% on glipizide. Consider deprescribing.",
    'luis-herrera': 'Prediabetes to type 2 diabetes with albuminuria over eight years.',
    'denise-carter': 'Four BP medications and potassium 3.2. Not yet screened for primary aldosteronism.',
    'harold-jennings': "eGFR 24, heavy albuminuria and potassium 5.4. Each kidney medication needs a safety check.",
    'kevin-moriarty': "Normal liver enzymes, but an indeterminate FIB-4.",
    'jerome-washington': "A1c 9.8% to 6.4% and UACR 186 to 24 in three years, with 52 lb of weight loss.",
}
LIGHTS = {"act": "Act today", "due": "Due", "info": "Ask", "ok": "Nothing due", "check": "To check", "talk": "To discuss", "est": "", "na": "Doesn't apply"}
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
    def visit(pid: str) -> tuple:
        record = showcase.get(pid)
        on = showcase.visits_of(record)[-1]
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
    out["library"] = [{k: p[k] for k in ("id", "name", "age", "sex", "headline", "series")} for p in catalog.values() if p["featured"]]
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

    # Every event on one chart
    out["events"] = []
    for pid in EVENT_PATIENTS:
        record, on, _ = visit(pid)
        session = WorksheetSession()
        res = showcase.run_visit(record, on, session)
        report, mods = res["report"], res["modules"]
        act = {a["domain_id"]: a for a in report["actions"]}
        sim = simulate(session, {})
        tabs = {t["id"]: t for t in mods["tabs"]}

        def first(text: str) -> str:
            return re.split(r"(?<=\.) (?=[A-Z])", text)[0].rstrip(".")

        heart, lit = [], False
        for key in ("lipid_lowering", "blood_pressure"):
            a = act[key]
            m = re.match(r"LDL-C (\d+); target <(\d+)", a["supporting"])
            if a["headline"].startswith("Currently receiving") and m and int(m[1]) < int(m[2]):
                continue  # on treatment and at target
            heart.append(first(a["supporting"]) if a["headline"].startswith("Currently receiving") else a["headline"])
            lit = lit or a["state"] == "action"
        prevent = report["prevent"]
        talk = any("reasonable" in h for h in heart)  # an option to weigh together is not "nothing due"
        rows = [("Heart attack and stroke", "act" if lit else "talk" if talk else "ok", ". ".join(heart), prevent["ascvd_10y"], "10-year risk")]
        if "heart_failure" in act:
            rows.append(("Heart failure", "act", act["heart_failure"]["headline"], prevent["hf_10y"], "10-year risk"))
        else:
            o = next(o for o in sim["options"] if o["id"] == "bp_hf")
            rows.append(("Heart failure", "est", f"{o['name']}: {round(prevent['hf_10y'])}% to {round(o['risk_after'])}%", prevent["hf_10y"], "10-year risk"))
        k = act["kidney_protection"]
        kfre = sim["now"].get("kfre_5y") if k["state"] != "complete" else None
        kidney_text = k["headline"] if k["state"] == "complete" else first(re.sub(r" \([^)]*\)", "", k["supporting"]))
        rows.append(("Kidney failure", "ok" if k["state"] == "complete" else "act", kidney_text, kfre, "5-year risk"))
        for key, module, name in (("fracture", "bone", "Fracture and falls"), ("cancer", "cancer", "Cancer"), ("liver", "liver", "Liver disease"), ("aorta", "aorta", "Aortic aneurysm")):
            a = mods[module]["surfaces"]["actions"][0]
            parts = [a["headline"], a["supporting"]]
            tile = tabs[key]["status"]
            if tile == "Finding to check":  # nothing due, one finding to read
                parts = [re.sub(r" \d+ findings? to check in Why\.?", "", a["supporting"]), a["why"]["because"][-1]["text"]]
            elif key == "liver" and tabs[key]["light"] == "ok":
                fib4 = [x.split(" (")[0] for x in (report.get("status_lines") or {}).get("liver", []) if x.startswith("FIB-4 ")]
                parts = [fib4[0].split(". ")[0] if fib4 else a["headline"]]
            elif "?" in a["headline"] or a["supporting"].startswith(a["headline"].split()[0]):
                parts = [a["supporting"]]
            text = ". ".join(x.rstrip(".") for x in parts if x)
            hip = mods[module]["surfaces"]["roadmap"].get("hip_per_100")
            rows.append((name, "check" if tile == "Finding to check" else tabs[key]["light"], "" if tabs[key]["light"] == "na" else text, hip, "10-year risk, hip"))
        headline, words = EVENT_WORDS[pid]
        for row, (engine_line, _) in zip(rows, words, strict=True):
            if esc(row[2]) != esc(engine_line):
                raise SystemExit(f"{pid}, {row[0]}: the engine now says {row[2]!r}. Reword EVENT_WORDS.")
        rows = [(n, light, said, number, span) for (n, light, _, number, span), (_, said) in zip(rows, words)]
        out["events"].append({"id": pid, "name": catalog[pid]["name"], "age": catalog[pid]["age"], "headline": headline, "rows": rows})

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
    tabs_html, boards = "", ""
    for i, p in enumerate(d["events"]):
        tabs_html += f'<button type="button" role="tab" id="ev-t{i}" aria-controls="ev-p{i}" aria-selected="{"true" if i == 0 else "false"}"{"" if i == 0 else " tabindex=" + chr(34) + "-1" + chr(34)}>{esc(p["name"])}, {p["age"]}</button>'
        rows_html = ""
        for name, light, text, number, span in p["rows"]:
            num = f'<span class="ev-n"><b>{round(number)}%</b><small>{span}</small></span>' if number else ""
            rows_html += f'<li class="{light}">{f'<span class="ev-s">{LIGHTS[light]}</span>' if LIGHTS[light] else ""}<h3>{name}</h3><p>{esc(text)}</p>{num}</li>'
        boards += (f'\n      <div class="ev-board" role="tabpanel" id="ev-p{i}" aria-labelledby="ev-t{i}"{"" if i == 0 else " hidden"}><p class="ev-who">{esc(p["headline"])}</p>'
                   f'<ul class="ev-list">{rows_html}</ul><a class="go" href="https://app.riskcontinuum.health/try?case={p["id"]}">Open {esc(p["name"].split()[0])}&rsquo;s chart</a></div>')
    lib = ""
    for p in d["library"]:
        s = p["series"]
        first, last = s["points"][0], s["points"][-1]
        lib += (f'\n      <li><a href="https://app.riskcontinuum.health/try?case={p["id"]}"><span class="lib-who">{esc(p["name"])}, {p["age"]}</span>'
                f'<span class="lib-num">{s["label"]} <b>{first[1]:g}</b> to <b>{last[1]:g}</b> <small>{esc(s["unit"])}</small></span>'
                f'<span class="lib-yrs">{first[0][:4]} to {last[0][:4]}</span><span class="lib-story">{esc(LIBRARY_WORDS[p["id"]])}</span></a></li>')
    return {
        "index.html": {
            "events": f'<div class="ev-tabs" role="tablist" aria-label="Demo patients">{tabs_html}</div>{boards}\n      ',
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
