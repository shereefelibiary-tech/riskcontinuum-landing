#!/usr/bin/env python3
"""Export documentation from a pinned engine checkout, without importing the app.

Usage: python scripts/refresh-methods-data.py /path/to/engine/source
Only the canonical RSS constants/dataclass and its pure documentation helpers
are evaluated, plus the evidence registry, the lever evidence standard and the
plan-item evidence cards (pure data and functions of the registry), which give
the option catalog and plan-item tables. This script does not assess patients
or alter clinical rules.
"""
from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
import hashlib
from html import escape
import json
from pathlib import Path
import re
import subprocess
from typing import Any, Optional

ROOT = Path(__file__).resolve().parents[1]
ENGINE_REVISION = "3f14b8f348088bc847e78999eeb488df1fbe1bd6"
SOURCE_FILES = (
    "modules/levels/level_classifier.py", "modules/levels/definitions.py",
    "modules/levels/descriptors.py", "modules/rss/engine.py",
    "core/kidney_categories.py", "core/hypertension.py", "core/version.py",
    "modules/lipids/severe_hypercholesterolemia.py",
    "modules/prevent/eligibility.py", "modules/prevent/precision.py",
    "modules/prevent/treatment_effects.py", "api/simulate.py",
    "modules/prevent/option_effects.py", "modules/prevent/relative_reduction.py",
    "modules/actions/plan_options.py", "modules/prevent/lipid_bands.py",
    "modules/lipids/cac_zero_policy.py",
    "modules/liver/fib4.py", "modules/kidney/kfre.py", "modules/heart_failure/pre_hf.py",
    "modules/hypertension/primary_aldosteronism.py", "modules/af/stroke_prevention.py",
    "modules/evidence/registry.py", "modules/evidence/lever_standard.py", "modules/prevent/plan_goals.py",
)
CURVES = {"ascvd": "Heart attack and stroke (PREVENT 10-year ASCVD)", "hf": "Heart failure (PREVENT 10-year)",
          "kidney": "Kidney failure (KFRE 5-year)"}
COMBINE = {"multiplied": "Multiplies into the plan", "replaces": "Replaces the separate statin and BP effects (never stacked)",
           "own_lane": "Its own outcome", "alone": "Always shown on its own, never combined"}
SHORT = {"ctt": "CTT", "ukpds34": "UKPDS 34", "flow": "FLOW", "smart": "SMART-C", "fidelity": "FIDELITY",
         "ssass": "SSaSS", "ukpds34": "UKPDS 34 (1998)", "clear": "CLEAR Outcomes", "fourier": "FOURIER", "improve": "IMPROVE-IT", "ascend": "ASCEND",
         "predimed": "PREDIMED", "joseph": "Joseph"}
# Plan items: when each card applies (the engine's gates, in words) and the card that gives its benefit.
PLAN_ITEMS = (
    ("Metformin", "Engine suggests metformin; type 2 diabetes", "metformin_evidence", ()),
    ("Metformin", "Engine suggests metformin to prevent diabetes; prediabetes", "metformin_prevention_evidence", (False,)),
    ("Metformin", "As above, with prior gestational diabetes", "metformin_prevention_evidence", (True,)),
    ("GLP-1 medicine", "Engine suggests a GLP-1; type 2 diabetes outside FLOW's population", "glp1_evidence", ()),
    ("GLP-1 medicine", "Engine suggests a GLP-1 for weight; no diabetes", "glp1_weight_evidence", ()),
    ("GLP-1 medicine", "Secondary prevention: prior MI, stroke or symptomatic PAD; BMI 27 or more; age 45 or more; no diabetes",
     "glp1_select_evidence", ()),
)


STRATA = {"diabetes_ckd": "type 2 diabetes with CKD", "diabetes": "type 2 diabetes", "hf_ckd_3a": "CKD G3a",
          "hf_ckd_3b": "CKD G3b", "hf_ckd_4_5": "CKD G4-5"}


def _short(ref: str) -> str:
    parts = ref.split("_")
    if parts[0] in SHORT and "(" in SHORT[parts[0]]:
        return SHORT[parts[0]]
    year = next((p for p in parts if p.isdigit() and len(p) == 4), "")
    rest = "_".join(parts[parts.index(year) + 1:]) if year else ""
    stratum = f", {STRATA[rest]}" if rest in STRATA else ""
    return f"{SHORT.get(parts[0], parts[0].capitalize())} {year}{stratum}".strip()


def catalog(source: Path) -> dict:
    """The option catalog and plan items, from the engine's registry, lever standard and evidence cards."""
    import sys

    sys.path.insert(0, str(source))
    try:
        from modules.evidence.lever_standard import LEVERS, verdict
        from modules.evidence.registry import REGISTRY
        from modules.prevent import plan_goals
        names = {}
        tree = ast.parse((source / "modules/prevent/option_effects.py").read_text())
        for node in tree.body:
            if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", "") == "OPTION_COPY":
                names = {k: v["name"] for k, v in ast.literal_eval(node.value).items()}
        options = []
        for lever, e in LEVERS.items():
            problems = verdict(e)
            effects = []
            for ref in e.magnitude_refs:
                r = REGISTRY[ref]
                withheld = problems.get(f"{lever}:{ref}") or problems.get(lever) or []
                effects.append({"ref": ref, "source": _short(ref), "citation": r.citation, "doi": r.doi, "unit": r.unit if r.unit.startswith("per ") else "",
                                "point": r.point, "low": r.low, "high": r.high,
                                "on_curve": not withheld, "withheld_because": "; ".join(withheld)})
            options.append({"id": lever, "name": names.get(lever, lever), "curve": e.curve, "population": e.population,
                            "endpoint": e.endpoint, "endpoint_match": e.endpoint_match, "combination": e.combination.method,
                            "effects": effects})
        items = []
        for name, when, fn, args in PLAN_ITEMS:
            card = getattr(plan_goals, fn)(*args)
            items.append({"item": name, "when": when, "states": card["outcome"], "basis": card["basis"],
                          "trial_result": [{k: b.get(k) for k in ("label", "per_100", "low", "high", "p_value", "ref")} for b in card.get("bars") or []],
                          "summary": card["summary"], "ref": card["ref"],
                          "citation": REGISTRY[card["ref"]].citation, "doi": REGISTRY[card["ref"]].doi})
        return {"options": options, "plan_items": items}
    finally:
        sys.path.remove(str(source))
        for mod in [m for m in sys.modules if m == "modules" or m.startswith("modules.")]:
            del sys.modules[mod]


def _fmt(x: float) -> str:
    if x is None:
        return ""
    text = f"{x:.3f}".rstrip("0")
    return text if len(text.split(".")[1]) >= 2 else f"{x:.2f}"


def _link(x: dict) -> str:
    text = escape(x["source"])
    return f'<a href="https://doi.org/{escape(x["doi"])}" title="{escape(x["citation"])}">{text}</a>' if x.get("doi") else text


def catalog_html(cat: dict) -> str:
    rows = []
    for o in cat["options"]:
        eff = "<br>".join(
            f'{_link(x)}: {_fmt(x["point"])} ({_fmt(x["low"])}&ndash;{_fmt(x["high"])}){" " + escape(x["unit"]) if x["unit"] else ""}'
            + ("" if x["on_curve"] else f' &middot; <i>not on the curve: {escape(x["withheld_because"].split(": ", 1)[-1])}</i>')
            for x in o["effects"])
        on_curve = any(x["on_curve"] for x in o["effects"])
        role = COMBINE[o["combination"]] if on_curve else "Plan item, never on the curve"
        if o["combination"] == "replaces" and on_curve and o["id"] != "combo":
            role = "Never stacked on the effects it overlaps"
        rows.append(f'<tr><th scope="row">{escape(o["name"])}<br><small>{escape(CURVES[o["curve"]])}; {escape(role[0].lower() + role[1:])}</small></th>'
                    f'<td>{escape(o["population"])}</td><td>{eff}</td><td>{escape(o["endpoint"])} ({escape(o["endpoint_match"])})</td></tr>')
    table = ('<div class="table-scroll" tabindex="0" role="region" aria-label="Option catalog"><table><caption>Option catalog: '
             'every option and the trial effect behind it, from the engine&rsquo;s evidence registry and lever standard.</caption>'
             '<thead><tr><th scope="col">Option (outcome; in the plan)</th><th scope="col">Trial population</th>'
             '<th scope="col">Effect (95% interval)</th><th scope="col">Trial endpoint (vs the curve)</th></tr></thead>'
             f'<tbody>{"".join(rows)}</tbody></table></div>')
    items = []
    for p in cat["plan_items"]:
        bars = "; ".join(
            f'{escape(b["label"])}: 100 &rarr; {b["per_100"]}' + (f' ({b["low"]}&ndash;{b["high"]})' if b["low"] is not None else f' (P = {b["p_value"]})')
            for b in p["trial_result"]) or "In words only"
        items.append(f'<tr><th scope="row">{escape(p["item"])}<br><small>{escape(p["when"])}</small></th><td>{escape(p["states"])} &middot; {escape(p["basis"])}</td>'
                     f'<td>{bars}</td><td>{_link({"source": _short(p["ref"]), "doi": p["doi"], "citation": p["citation"]})}</td></tr>')
    plan = ('<div class="table-scroll" tabindex="0" role="region" aria-label="Plan items"><table><caption>Plan items: indicated treatments '
            'whose trial gives no number on the curve for this patient. Each states its own trial benefit.</caption>'
            '<thead><tr><th scope="col">Item (shown when)</th><th scope="col">States</th>'
            '<th scope="col">Trial result (events per 100 on the comparator)</th><th scope="col">Source</th></tr></thead>'
            f'<tbody>{"".join(items)}</tbody></table></div>')
    return table + "\n" + plan


def export(source: Path) -> dict:
    scope: dict[str, Any] = {"dataclass": dataclass, "Any": Any, "Optional": Optional}
    kidney = ast.parse((source / "core/kidney_categories.py").read_text())
    for node in kidney.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    scope[target.id] = node.value.value
    rss = ast.parse((source / "modules/rss/engine.py").read_text())
    allowed = []
    for node in rss.body:
        if isinstance(node, ast.ClassDef) and node.name == "RssScoringBand":
            allowed.append(node)
        elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.startswith("RSS_") for t in node.targets):
            allowed.append(node)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id.startswith("RSS_"):
            allowed.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name in {"_methodology_band_rows", "get_rss_scoring_methodology"}:
            allowed.append(node)
    # Future annotations avoid evaluating unrelated application type names.
    selected = ast.Module(body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0), *allowed], type_ignores=[])
    exec(compile(ast.fix_missing_locations(selected), "rss_documentation_export", "exec"), scope)
    method = scope["get_rss_scoring_methodology"]()
    bands = {}
    for key, value in scope.items():
        if key.startswith("RSS_") and isinstance(value, tuple):
            bands[key] = [dict(label=b.label, points=b.points, min_value=b.min_value, max_value=b.max_value, include_min=b.include_min, include_max=b.include_max) for b in value]
    level_source = (source / "modules/levels/level_classifier.py").read_text()
    rule_ids = list(dict.fromkeys(re.findall(r'"(LEVEL_(?:[1-5][A-C]?|INCOMPLETE)_[A-Z0-9_]+)"', level_source)))
    return {
        "document_version": "2.0", "reviewed_on": "2026-12-26",
        "engine_revision": ENGINE_REVISION,
        "source_sha256": {name: hashlib.sha256((source / name).read_bytes()).hexdigest() for name in SOURCE_FILES},
        "rss": method, "rss_exact_numeric_intervals": bands,
        "level_rule_ids": rule_ids,
        "interpretation": "RCCKM-specific rules and weights are prespecified implementation choices. Clinical evaluation is reported separately from software verification.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine_source", type=Path)
    args = parser.parse_args()
    data = export(args.engine_source)
    data["option_catalog"] = catalog(args.engine_source)
    destination = ROOT / "downloads/rcckm-methods-data-v1.json"
    head = subprocess.run(["git", "-C", str(args.engine_source), "rev-parse", "HEAD"], capture_output=True, text=True)
    if head.returncode == 0:
        if head.stdout.strip() != ENGINE_REVISION:
            raise ValueError("Engine HEAD differs from the documented revision; review and version the methods before updating the reference.")
        dirty = subprocess.run(["git", "-C", str(args.engine_source), "diff", "--quiet", "HEAD", "--", *SOURCE_FILES])
        if dirty.returncode != 0:
            raise ValueError("Reviewed engine files have uncommitted changes.")
    elif destination.is_file():
        previous = json.loads(destination.read_text())
        if previous.get("engine_revision") != ENGINE_REVISION or previous.get("source_sha256") != data["source_sha256"]:
            raise ValueError("Reference files differ from the retained fingerprints; use a clean checkout at the documented revision.")
    else:
        raise ValueError("First export requires a clean git checkout at the documented revision.")
    # Review proposals are document metadata, not part of the released engine's
    # canonical RSS/Level export. Preserve their explicit unreleased status.
    if destination.is_file():
        previous = json.loads(destination.read_text())
        for key in ("implementation_changes", "pending_changes"):
            if previous.get(key):
                data[key] = previous[key]
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    blocks = []
    for domain in data["rss"]["domains"]:
        rows = "".join(f'<tr><th scope="row">{escape(str(row["signal"]))}</th><td class="points">{escape(str(row["points"]))}</td><td>{escape(row["rationale"])}</td></tr>' for row in domain["rows"])
        blocks.append(f'<h4>{escape(domain["domain"])}</h4><div class="table-scroll" tabindex="0" role="region" aria-label="{escape(domain["domain"])} scoring"><table class="rss-table"><caption>{escape(domain["domain"])}: prespecified RSS weights</caption><thead><tr><th scope="col">Finding</th><th scope="col">Points</th><th scope="col">Scoring note</th></tr></thead><tbody>{rows}</tbody></table></div>')
    page = ROOT / "methods.html"
    content = page.read_text()
    content, count = re.subn(r"<!-- RSS-TABLES:START -->.*?<!-- RSS-TABLES:END -->", lambda _: "<!-- RSS-TABLES:START -->\n" + "\n".join(blocks) + "\n<!-- RSS-TABLES:END -->", content, flags=re.S)
    if count != 1:
        raise ValueError("Expected one canonical RSS table location")
    content, count = re.subn(r"<!-- OPTION-CATALOG:START -->.*?<!-- OPTION-CATALOG:END -->",
                             lambda _: "<!-- OPTION-CATALOG:START -->\n" + catalog_html(data["option_catalog"]) + "\n<!-- OPTION-CATALOG:END -->",
                             content, flags=re.S)
    if count != 1:
        raise ValueError("Expected one option catalog location")
    page.write_text(content)
    print(f"Exported {len(data['rss']['domains'])} RSS domains and {len(data['level_rule_ids'])} Level rule IDs from {ENGINE_REVISION[:7]}.")


if __name__ == "__main__":
    main()
