#!/usr/bin/env python3
"""Regenerate the home page's patient-view showcase from the app's engine.

Usage: python scripts/refresh-patient-view.py /absolute/path/to/rcckm-nextjs-preview

Runs the engine for the app's 58-year-old test patient
(api/tests/fixtures/ckm3_g3a_a2_full_prevent.txt, synthetic), the way the app's
patient view does: today's risks, every option the patient view shows (heart
attack and stroke, and heart failure), and the plan for every combination of
its choices. The words come from the app's own helpers (web/lib/patient-plan.ts),
run with Node. Writes the two JSON blocks (#pv-data, #pv-words) in how-it-works.html.
Nothing is typed by hand.
"""
from __future__ import annotations

import argparse
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = "api/tests/fixtures/ckm3_g3a_a2_full_prevent.txt"
ASSESSMENT_DATE = "2026-11-01"
KEEP = ("id", "name", "lane", "evidence", "counted", "lever_id", "fewer_per_100", "fewer_per_100_best",
        "fewer_per_100_worst", "relative_reduction", "risk_after", "harm_per_100", "why", "line", "long_term",
        "crosses_no_effect")


def engine_data(app: Path) -> dict:
    sys.path.insert(0, str(app))
    from api import worksheet_api as wa
    from api.headless_worksheet import WorksheetSession
    from api.sessions import parse_into_session
    from api.simulate import simulate

    session = WorksheetSession()
    session.state["input_assessment_date"] = ASSESSMENT_DATE
    parse_into_session(session, (app / FIXTURE).read_text(encoding="utf-8"))
    wa.inputs_changed(session)
    wa.assess(session)
    sim = simulate(session, {})
    now = sim["now"]
    # As the app's patient view: heart attack and stroke options it ranks, and heart failure options.
    ascvd = [o for o in sim["options"] if o["lane"] == "ascvd" and not o.get("clinician_only")]
    hf = [o for o in sim["options"] if o["lane"] == "hf"]
    levers = {lever["id"]: lever for lever in sim["levers"]}
    counted = [o["lever_id"] for o in ascvd if o["counted"] and o.get("lever_id") in levers]
    extras = [o["id"] for o in ascvd if not o["counted"]]
    plans = {}
    for n in range(len(counted) + 1):
        for chosen in combinations(sorted(counted), n):
            for m in range(len(extras) + 1):
                for extra in combinations(sorted(extras), m):
                    patch: dict = {}
                    for lever_id in chosen:
                        patch.update(levers[lever_id]["patch"])
                    patch.update({f"opt_{x}": True for x in extra})
                    if not patch:
                        continue
                    plan = simulate(session, patch)
                    rel = plan.get("relative_reduction") or {}
                    plans["+".join(chosen) + "|" + "+".join(extra)] = {
                        "a10": plan["plan"]["ascvd_10y"], "a30": plan["plan"]["ascvd_30y"], "cat": plan["plan"]["category"],
                        "rrr10": rel.get("ascvd_10y"), "rrr30": rel.get("ascvd_30y"), "possible": None,
                    }
    return {
        "today": {"ascvd_10y": now["ascvd_10y"], "ascvd_30y": now["ascvd_30y"], "hf_10y": now.get("hf_10y"), "category": now["category"]},
        "horizon": sim.get("patient_view_horizon_years") or 10,
        "options": [{k: o.get(k) for k in KEEP} for o in ascvd + hf],
        "plans": plans,
        "thirty_note": sim["method"]["thirty_year_note"],
        "_levers": [{"id": l["id"], "kind": l["kind"], "title": l["title"], "ascvd_10y": l.get("ascvd_10y")} for l in sim["levers"]],
        "_goals": [{"id": g["id"], "title": g["goal"]} for g in sim.get("goals") or []],
    }


NODE = r"""
import * as P from %(helpers)s;
const D = JSON.parse(await new Promise((r) => { let s = ""; process.stdin.on("data", (c) => (s += c)); process.stdin.on("end", () => r(s)); }));
const goals = P.splitLevers(D._levers, D.today.ascvd_10y, D._goals).goals.map((g) => g.name);
const word = (o) => {
  const today = o.lane === "hf" ? D.today.hf_10y : D.today.ascvd_10y;
  const unclear = o.crosses_no_effect ?? o.fewer_per_100_worst <= 0;
  const t = P.onThirtyYears(o);
  return {
    id: o.id, lane: o.lane, counted: o.counted, lever: o.lever_id, name: o.name, line: o.line,
    evidence: o.evidence, evidenceLabel: P.EVIDENCE_LABEL[o.evidence], why: P.whyText(o.why),
    ten: { unclear, fewer: unclear ? null : P.fewerPeople(o, today), rel: unclear ? null : o.relative_reduction ?? null,
           range: P.rangeText(o), pt: o.fewer_per_100, lo: o.fewer_per_100_worst, hi: o.fewer_per_100_best },
    longLine: P.longTermText(o.long_term),
    thirty: t ? { fewer: P.fewerPeople(t.estimate, t.today), rel: t.estimate.relative_reduction ?? null, range: P.rangeText(t.estimate),
                  pt: t.estimate.fewer_per_100, lo: t.estimate.fewer_per_100_worst, hi: t.estimate.fewer_per_100_best,
                  tenLine: P.tenYearLine(o, today) } : null,
    noThirtyLine: t ? null : P.tenYearLine(o, today),
  };
};
const ascvd = D.options.filter((o) => o.lane === "ascvd"), hf = D.options.filter((o) => o.lane === "hf");
process.stdout.write(JSON.stringify({
  goals,
  words: { options: D.options.map(word), order30: [...P.orderForHorizon(ascvd, 30), ...hf].map((o) => o.id) },
}));
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("app", type=Path)
    args = parser.parse_args()
    app = args.app.resolve()
    data = engine_data(app)
    script = ROOT / "scripts" / ".pv-words.mjs"
    script.write_text(NODE % {"helpers": json.dumps(str(app / "web/lib/patient-plan.ts"))}, encoding="utf-8")
    try:
        out = subprocess.run(["node", "--experimental-strip-types", "--no-warnings", str(script)], input=json.dumps(data),
                             capture_output=True, text=True, check=True).stdout
    finally:
        script.unlink(missing_ok=True)
    node = json.loads(out)
    data["goals"] = node["goals"]
    for key in ("_levers", "_goals"):
        data.pop(key)
    html_path = ROOT / "how-it-works.html"
    html = html_path.read_text(encoding="utf-8")
    for tag, value in (("pv-data", data), ("pv-words", node["words"])):
        pattern = re.compile(rf'(<script type="application/json" id="{tag}">)(.*?)(</script>)', re.S)
        assert pattern.search(html), tag
        html = pattern.sub(lambda m: m.group(1) + json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + m.group(3), html, count=1)
    html_path.write_text(html, encoding="utf-8")
    print(f"options: {[o['id'] for o in data['options']]}; plans: {len(data['plans'])}; goals: {data['goals']}")


if __name__ == "__main__":
    main()
