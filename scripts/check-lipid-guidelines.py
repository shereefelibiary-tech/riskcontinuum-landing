#!/usr/bin/env python3
"""Check the lipid guideline page's worked example against the app's engine.

Usage: python scripts/check-lipid-guidelines.py /absolute/path/to/rcckm-nextjs-preview

Loads the demo-gallery test patient `prediabetes_insulin_resistance` the way the
app's clinical snapshots do (tools/clinical_snapshots.py), then confirms that
lipid-guidelines.html carries the engine's own words and numbers: the EMR note,
the patient roadmap, both PREVENT estimates, the lipid action, its guideline
recommendation and the goals. Exits non-zero, listing what differs, when the
engine output and the page disagree. Run it after any engine change that
touches this patient (its snapshot file changes), and update the page by hand.
"""
from __future__ import annotations

import argparse
import html
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "lipid-guidelines.html"
CASE = "prediabetes_insulin_resistance"


def page_text() -> str:
    raw = PAGE.read_text(encoding="utf-8")
    raw = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return re.sub(r"\s+", " ", text)


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def engine(app: Path) -> dict:
    sys.path.insert(0, str(app))
    from api import worksheet_api as wa
    from tools.clinical_snapshots import _demo_session

    session = _demo_session(CASE)
    report = wa.assess(session)
    note = str(report["emr_note"]).split("\n\n<", 1)[0]
    note = re.sub(r"\n+(?:RCCKM|Risk Continuum) [^\n]*\| Build [^\n]*$", "", note)  # version footer is omitted on the page
    return {"report": report, "note": note, "roadmap": str(report["panels"]["roadmap_text"])}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("app", type=Path, help="path to a checkout of rcckm-nextjs-preview")
    args = parser.parse_args()
    data = engine(args.app.resolve())
    report, text = data["report"], page_text()
    prevent = report["prevent"]
    lipid = next(a for a in report["actions"] if a["domain_id"] == "lipid_lowering")
    plaque = next(a for a in report["actions"] if a["domain_id"] == "plaque_cac")
    rec = lipid["why"]["recommendations"][0]
    expected = {
        "10-year PREVENT-ASCVD": f"{prevent['ascvd_10y']:.2f}%",
        "30-year PREVENT-ASCVD": f"{prevent['ascvd_30y']:.2f}%",
        "total CVD 10y": f"{prevent['total_cvd_10y']:.2f}%",
        "total CVD 30y": f"{prevent['total_cvd_30y']}%",
        "10-year plain line": prevent["plain_line"],
        "30-year plain line": prevent["trajectory_line"],
        "lipid headline": lipid["headline"],
        "lipid rationale": lipid["supporting"],
        "lipid hover": lipid["hover"],
        # The page spells "§4.2.3.7 Rec 3" as "§4.2.3.7, Recommendation 3".
        "recommendation section": rec["label"].split(" Rec ")[0] + ", Recommendation " + rec["label"].split(" Rec ")[1],
        "recommendation grade": rec["grade"],
        "recommendation summary": rec["summary"],
        "plaque headline": plaque["headline"],
        "could change": lipid["why"]["could_change"][0]["label"],
    }
    for because in lipid["why"]["because"]:
        expected[f"because: {because['code']}"] = because["text"]
    for line in data["note"].splitlines():
        if line.strip():
            expected[f"note: {line[:40]}"] = line.strip()
    for line in data["roadmap"].splitlines():
        if line.strip():
            expected[f"roadmap: {line[:40]}"] = line.strip()
    missing = {k: v for k, v in expected.items() if flat(v) not in text}
    # The other direction: every line in the page's note and roadmap blocks must still be engine output.
    raw = PAGE.read_text(encoding="utf-8")
    shown = [html.unescape(re.sub(r"<[^>]+>", "", b)) for b in re.findall(r"<pre>(.*?)</pre>", raw, flags=re.S)]
    engine_lines = {flat(l) for l in (data["note"] + "\n" + data["roadmap"]).splitlines() if l.strip()}
    for block in shown:
        for line in block.splitlines():
            if line.strip() and flat(line) not in engine_lines:
                missing[f"page only: {line[:40]}"] = line.strip() + "  (on the page, no longer in engine output)"
    if missing:
        print(f"{len(missing)} engine value(s) not found on lipid-guidelines.html:")
        for key, value in missing.items():
            print(f"  - {key}: {value}")
        return 1
    print(f"lipid-guidelines.html matches the engine ({len(expected)} checks).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
