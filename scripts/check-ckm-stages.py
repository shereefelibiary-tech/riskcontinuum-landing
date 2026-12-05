#!/usr/bin/env python3
"""Check the CKM stages page's patient examples against the app's engine.

Usage: python scripts/check-ckm-stages.py /absolute/path/to/rcckm-nextjs-preview

Every engine quote on ckm-stages.html is marked in the HTML:
  data-case="<demo case id>"  the demo-gallery test patient it belongs to
  data-engine                 the element's text must appear in that patient's
                              engine output (EMR note, patient roadmap, panels)
  data-input="<field>"        the element's text must contain that patient's
                              input value (age, sex, bmi, sbp/dbp, labs, cac)
Each patient is loaded the way the app's clinical snapshots load it
(tools/clinical_snapshots.py). Exits non-zero, listing what differs. Run it
after any engine change that touches these patients, and update the page by
hand.
"""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
import html
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "ckm-stages.html"
VOID = {"br", "img", "meta", "link", "input", "hr", "source", "wbr"}


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def strip_tags(markup: str) -> str:
    markup = re.sub(r"<(script|style)\b.*?</\1>", " ", markup, flags=re.S | re.I)
    return flat(re.sub(r"<[^>]+>", " ", markup))


class Marked(HTMLParser):
    """Collects the text of every element carrying data-case."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[dict | None] = []
        self.items: list[dict] = []

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        a = dict(attrs)
        item = None
        if "data-case" in a:
            item = {"case": a["data-case"], "engine": "data-engine" in a, "input": a.get("data-input"), "text": ""}
            self.items.append(item)
        self.stack.append(item)

    def handle_endtag(self, tag):
        if tag not in VOID and self.stack:
            self.stack.pop()

    def handle_data(self, data):
        for item in self.stack:
            if item is not None:
                item["text"] += data


def engine_text(app: Path, case: str) -> tuple[str, object]:
    sys.path.insert(0, str(app))
    from api import worksheet_api as wa
    from tools.clinical_snapshots import _demo_session

    session = _demo_session(case)
    report = wa.assess(session)
    parts = [str(report["emr_note"]), str(report["panels"].get("roadmap_text", ""))]
    for panel in report["panels"].values():
        parts.append(strip_tags(str(panel)))
    return flat(" \n ".join(parts)), session.build_patient()


def input_value(patient, field: str) -> list[str]:
    if field == "sex":
        return {"female": ["woman", "female"], "male": ["man", "male"]}[patient.sex]
    if field == "bp":
        return [f"{patient.sbp:g}/{patient.dbp:g}"]
    value = getattr(patient, field)
    return [f"{value:g}" if isinstance(value, float) else str(value)]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("app", type=Path, help="path to a checkout of rcckm-nextjs-preview")
    parser.add_argument("--page", type=Path, default=PAGE, help="page to check (default: ckm-stages.html)")
    args = parser.parse_args()
    marked = Marked()
    page = args.page if args.page.is_absolute() else ROOT / args.page
    marked.feed(page.read_text(encoding="utf-8"))
    cache: dict[str, tuple[str, object]] = {}
    problems = []
    for item in marked.items:
        case = item["case"]
        if case not in cache:
            cache[case] = engine_text(args.app.resolve(), case)
        corpus, patient = cache[case]
        text = flat(item["text"])
        if item["engine"] and text not in corpus:
            problems.append(f"{case}: not in engine output: {text}")
        if item["input"] and not any(v in text for v in input_value(patient, item["input"])):
            problems.append(f"{case}: {item['input']} is {input_value(patient, item['input'])[0]}, page says: {text}")
    if not marked.items:
        problems.append("no data-case elements found")
    if problems:
        print(f"{len(problems)} difference(s) between {page.name} and the engine:")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"{page.name} matches the engine ({len(marked.items)} checks, {len(cache)} patients).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
