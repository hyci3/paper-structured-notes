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


def compact_ascii(s: str) -> str:
    """Like compact() but drops math-font glyphs (𝑎, 𝑌, ×) that some PDFs substitute."""
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]", "", compact(s))


STRUCTURAL_NAMES = {"abstract", "summary", "摘要", "概要"}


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


def card_text(value) -> str:
    """Flatten a paper_card field that may be a string, a {value} dict, or a list of them."""
    if isinstance(value, dict):
        return str(value.get("value", ""))
    if isinstance(value, list):
        parts = [str(v.get("value", "")) if isinstance(v, dict) else str(v) for v in value]
        return " ".join(p for p in parts if p.strip())
    return str(value or "")


def walk_anchors(node, path="root"):
    if isinstance(node, dict):
        if "page" in node and "quote" in node:
            yield path, node
        for k, v in node.items():
            yield from walk_anchors(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk_anchors(v, f"{path}[{i}]")


def walk_values(node, path="root"):
    """Yield (path, value-string) for field-like dicts that carry a 'value'."""
    if isinstance(node, dict):
        val = node.get("value")
        if isinstance(val, str):
            yield path, val, node
        for k, v in node.items():
            yield from walk_values(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk_values(v, f"{path}[{i}]")


def norm_term(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", s)
    return s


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
    checked = verified = unverified = loose = 0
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
                and compact(sec) not in STRUCTURAL_NAMES \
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
            elif compact_ascii(quote) and compact_ascii(quote) in compact_ascii(text):
                loose += 1
                warnings.append(f"{path}: quote matches only after stripping math/symbol glyphs "
                                f"(page {page}); prefer quoting prose around formulas")
            else:
                unverified += 1
                warnings.append(f"{path}: quote not found on page {page}: {quote[:60]!r}")

    # note coverage
    note = result.get("note") or {}
    card = (note.get("paper_card") or {}) if isinstance(note, dict) else {}
    metrics = {"sections": 0, "sections_with_anchor": 0, "section_anchor_coverage": None,
               "numeric_claims": 0, "numeric_claims_anchored": 0, "numeric_anchor_rate": None,
               "knowledge_points": 0, "duplicate_knowledge_points": 0,
               "key_findings_chars": 0, "material_digits": 0}
    if isinstance(note, dict):
        for key in CARD:
            if key not in card:
                warnings.append(f"paper_card missing element: {key}")
            elif isinstance(card[key], dict) and not str(card[key].get("value", "")).strip() \
                    and card[key].get("status") not in ("not_reported", "cannot_determine"):
                warnings.append(f"paper_card.{key} empty without honest status")

        # --- thin-content guard: dropping the paper's headline numbers is a silent quality
        # loss that anchor metrics never catch, so check it explicitly when material is numeric.
        kf = card.get("key_findings")
        kf_text = card_text(kf)
        digits = sum(len(re.findall(r"\d", t)) for t in pages.values()) if pages else 0
        metrics["key_findings_chars"] = len(kf_text.strip())
        metrics["material_digits"] = digits
        if kf_text.strip() and digits >= 200:
            if not re.search(r"\d", kf_text):
                warnings.append(
                    "paper_card.key_findings cites no number while the material reports "
                    f"{digits} digits; state the headline quantitative result with its unit")
            elif len(kf_text.strip()) < 80:
                warnings.append(
                    f"paper_card.key_findings looks thin ({len(kf_text.strip())} chars) for "
                    "material of this density; list the main findings separately")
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

        # --- coverage metrics (structure only, never semantic correctness)
        sec_stats = []
        for idx, s in enumerate(sections):
            if not isinstance(s, dict):
                continue
            n_anchor = sum(1 for _ in walk_anchors(s))
            has_content = any(
                isinstance(s.get(k), dict)
                and s[k].get("status") not in ("not_reported", "cannot_determine")
                and str(s[k].get("value", "")).strip()
                for k in ("purpose", "method", "results", "conclusion"))
            sec_stats.append((s.get("title") or f"#{idx}", n_anchor, has_content))
        covered = sum(1 for _, n, _ in sec_stats if n > 0)
        metrics["sections"] = len(sec_stats)
        metrics["sections_with_anchor"] = covered
        if sec_stats:
            metrics["section_anchor_coverage"] = round(covered / len(sec_stats), 3)
            if len(sec_stats) >= 3 and covered / len(sec_stats) < 0.6:
                warnings.append(f"low section anchor coverage: {covered}/{len(sec_stats)}")
        no_anchor = [t for t, n, has in sec_stats if has and n == 0]
        if no_anchor:
            warnings.append("sections with content but no anchor: " + ", ".join(no_anchor))

        numeric_total = numeric_anchored = 0
        for path, val, node in walk_values(note, "note"):
            if not re.search(r"\d", val):
                continue
            if node.get("status") in ("not_reported", "cannot_determine"):
                continue
            if "identifier" in path or "venue_year" in path:
                continue
            numeric_total += 1
            if isinstance(node.get("anchor"), dict):
                numeric_anchored += 1
            else:
                warnings.append(f"{path}: numeric claim without anchor")
        metrics["numeric_claims"] = numeric_total
        metrics["numeric_claims_anchored"] = numeric_anchored
        if numeric_total:
            metrics["numeric_anchor_rate"] = round(numeric_anchored / numeric_total, 3)

        terms, defs, aliases = {}, {}, {}
        dup = 0
        for k in kps:
            if not isinstance(k, dict):
                continue
            kid = k.get("id")
            t = norm_term(str(k.get("term", "")))
            d = norm_term(str(k.get("definition", "")))
            if t:
                if t in terms:
                    dup += 1
                    warnings.append(f"duplicate knowledge_point term {k.get('term')!r} ({terms[t]} vs {kid})")
                else:
                    terms[t] = kid
            if len(d) >= 12:
                if d in defs:
                    dup += 1
                    warnings.append(f"duplicate knowledge_point definition ({defs[d]} vs {kid})")
                else:
                    defs[d] = kid
            for a in (k.get("aliases") or []):
                na = norm_term(str(a))
                if not na:
                    continue
                if na in aliases and aliases[na] != kid:
                    warnings.append(f"alias {a!r} shared by {aliases[na]} and {kid}")
                aliases.setdefault(na, kid)
        for na, kid in aliases.items():
            if na in terms and terms[na] != kid:
                warnings.append(f"alias collides with the term of {terms[na]} (used by {kid})")
        metrics["knowledge_points"] = len(ids)
        metrics["duplicate_knowledge_points"] = dup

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
        "anchors_verified_loose": loose,
        "anchors_unverified": unverified,
        "metrics": metrics,
        "structure_only": True,
        "semantic_validation": "not_performed",
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"valid={summary['valid']}  contract_fields={len(names)}  anchors={checked} "
              f"(verified={verified}, loose={loose}, unverified={unverified})")
        cov = metrics["section_anchor_coverage"]
        rate = metrics["numeric_anchor_rate"]
        print(f"coverage: {metrics['sections_with_anchor']}/{metrics['sections']} sections anchored"
              + (f" ({cov:.0%})" if cov is not None else "")
              + f"; numeric claims anchored {metrics['numeric_claims_anchored']}/{metrics['numeric_claims']}"
              + (f" ({rate:.0%})" if rate is not None else "")
              + f"; knowledge_points {metrics['knowledge_points']}"
              + (f" ({metrics['duplicate_knowledge_points']} duplicate)" if metrics["duplicate_knowledge_points"] else ""))
        for e in errors:
            print(f"  ERROR: {e}")
        for w in warnings:
            print(f"  WARN:  {w}")
        print("NOTE: structure-only check; semantic correctness is not verified here.")

    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
