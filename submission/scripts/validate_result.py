#!/usr/bin/env python3
"""Structural and anchor validator for weekly-skill result.json.

Checks (structure only — never claims semantic correctness):
  * result.json parses and carries case_id;
  * every output_contract field from case.json is present (no rename/drop);
  * status is in the allowed enum; partial has a status_reason;
  * every {page, quote} anchor has an in-range page and its quote matches the
    page text after whitespace/hyphen normalization (when pages.jsonl is given);
  * paper_card covers the six required elements; section order is increasing;
  * knowledge-point ids are unique; semantic_validation is declared.

Exit codes: 0 no errors (warnings allowed), 1 structural errors, 2 usage/IO error.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

STATUS = {"success", "partial", "failed", "blocked", "material_missing",
          "cannot_determine", "refused", "not_run"}
CARD = ["research_question", "data", "method", "conditions", "key_findings", "limitations"]


def compact(s: str) -> str:
    s = s.replace("-\n", "").replace("-\r\n", "")
    # remove hyphens between letters so "under-trained" and "under-\ntrained" both normalize
    s = re.sub(r"(?<=[A-Za-z])-(?=[A-Za-z])", "", s)
    s = re.sub(r"\s+", "", s)
    return s.lower()


def contract_fields(case: dict) -> list:
    oc = case.get("output_contract") or case.get("output_contracts") or case.get("expected_fields")
    names = []
    if isinstance(oc, dict):
        names = list(oc.keys())
    elif isinstance(oc, list):
        for item in oc:
            if isinstance(item, str):
                names.append(item)
            elif isinstance(item, dict):
                for k in ("name", "field", "key", "id", "path"):
                    if isinstance(item.get(k), str):
                        names.append(item[k])
                        break
    elif isinstance(oc, str):
        names = [oc]
    return [n for n in names if isinstance(n, str) and n]


def walk_anchors(node, path="root"):
    if isinstance(node, dict):
        if "page" in node and "quote" in node:
            yield path, node
        for k, v in node.items():
            yield from walk_anchors(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk_anchors(v, f"{path}[{i}]")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser()
    ap.add_argument("--result", required=True)
    ap.add_argument("--case", default="")
    ap.add_argument("--pages", default="")
    ap.add_argument("--structure", default="")
    ap.add_argument("--json", action="store_true", help="emit machine-readable summary")
    args = ap.parse_args()

    errors, warnings = [], []
    try:
        with open(args.result, "r", encoding="utf-8") as fh:
            result = json.load(fh)
    except FileNotFoundError:
        print(f"ERROR: result not found: {args.result}", file=sys.stderr)
        sys.exit(2)
    except json.JSONDecodeError as exc:
        print(f"ERROR: result is not valid JSON: {exc}", file=sys.stderr)
        sys.exit(2)

    if not isinstance(result, dict):
        print("ERROR: result.json top level must be an object", file=sys.stderr)
        sys.exit(1)

    case = {}
    if args.case:
        try:
            with open(args.case, "r", encoding="utf-8") as fh:
                case = json.load(fh)
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"case.json unreadable ({exc}); contract check skipped")

    pages = {}
    if args.pages:
        try:
            with open(args.pages, "r", encoding="utf-8") as fh:
                for line in fh:
                    if line.strip():
                        rec = json.loads(line)
                        pages[int(rec["page"])] = rec.get("text", "")
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"pages.jsonl unreadable ({exc}); anchor page check skipped")

    structure = {}
    if args.structure:
        try:
            with open(args.structure, "r", encoding="utf-8") as fh:
                structure = json.load(fh)
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"structure.json unreadable ({exc})")

    # case_id
    if "case_id" not in result:
        errors.append("missing case_id")
    elif case.get("case_id") is not None and str(result.get("case_id")) != str(case.get("case_id")):
        errors.append(f"case_id mismatch: result={result.get('case_id')!r} case={case.get('case_id')!r}")

    # contract fields
    names = contract_fields(case)
    if case and not names:
        warnings.append("case.json has no recognizable output_contract; field check skipped")
    missing = [n for n in names if n not in result]
    if missing:
        errors.append("missing output_contract fields: " + ", ".join(missing))
    empty = [n for n in names if n in result and result[n] in (None, "", [], {})]
    if empty:
        warnings.append("empty output_contract fields: " + ", ".join(empty))

    # status
    status = result.get("status")
    if status not in STATUS:
        errors.append(f"invalid status: {status!r}; allowed={sorted(STATUS)}")
    if status == "partial" and not str(result.get("status_reason", "")).strip():
        errors.append("status=partial requires non-empty status_reason")

    # anchors
    page_count = structure.get("page_count") or (max(pages) if pages else 0)
    section_titles = [s.get("title", "") for s in (structure.get("sections") or [])
                      if isinstance(s, dict) and s.get("title")]
    checked = verified = unverified = 0
    for path, anchor in walk_anchors(result):
        quote = anchor.get("quote")
        page = anchor.get("page")
        if not isinstance(quote, str) or not quote.strip():
            errors.append(f"{path}: anchor quote empty")
            continue
        if len(quote.split()) > 15:
            warnings.append(f"{path}: quote longer than 15 words")
        if not isinstance(page, int) or isinstance(page, bool) or page < 1:
            errors.append(f"{path}: anchor page must be positive int, got {page!r}")
            continue
        sec = anchor.get("section")
        if isinstance(sec, str) and sec and section_titles \
                and not any(sec == t or sec in t or t in sec for t in section_titles):
            warnings.append(f"{path}: anchor.section {sec!r} matches no detected section")
        checked += 1
        if page_count and page > page_count:
            errors.append(f"{path}: anchor page {page} > page_count {page_count}")
            continue
        if pages:
            text = pages.get(page, "")
            if compact(quote) in compact(text):
                verified += 1
            else:
                unverified += 1
                warnings.append(f"{path}: quote not found on page {page}: {quote[:60]!r}")

    # note coverage
    note = result.get("note") or {}
    card = (note.get("paper_card") or {}) if isinstance(note, dict) else {}
    if isinstance(note, dict):
        for key in CARD:
            if key not in card:
                warnings.append(f"paper_card missing element: {key}")
            elif isinstance(card[key], dict) and not str(card[key].get("value", "")).strip() \
                    and card[key].get("status") not in ("not_reported", "cannot_determine"):
                warnings.append(f"paper_card.{key} empty without honest status")
        sections = note.get("sections") or []
        if not sections:
            warnings.append("note.sections is empty")
        orders = [s.get("order") for s in sections if isinstance(s, dict)]
        if orders and orders != sorted(orders):
            errors.append("note.sections order is not increasing")
        kps = note.get("knowledge_points") or []
        ids = [k.get("id") for k in kps if isinstance(k, dict)]
        if len(ids) != len(set(ids)):
            warnings.append("duplicate knowledge_point ids")
        if not kps:
            warnings.append("note.knowledge_points is empty")

    if "semantic_validation" not in result:
        warnings.append("semantic_validation not declared (write not_performed if not reviewed)")

    unc = result.get("uncertainty")
    if not isinstance(unc, dict):
        warnings.append("uncertainty missing or not an object")
    else:
        for key in ("not_reported", "cannot_determine", "conflicts"):
            if key not in unc:
                warnings.append(f"uncertainty.{key} missing")

    summary = {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "contract_fields": len(names),
        "anchors_checked": checked,
        "anchors_verified": verified,
        "anchors_unverified": unverified,
        "structure_only": True,
        "semantic_validation": "not_performed",
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"valid={summary['valid']}  contract_fields={len(names)}  anchors={checked} "
              f"(verified={verified}, unverified={unverified})")
        for e in errors:
            print(f"  ERROR: {e}")
        for w in warnings:
            print(f"  WARN:  {w}")
        print("NOTE: structure-only check; semantic correctness is not verified here.")

    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
