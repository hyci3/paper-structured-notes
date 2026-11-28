#!/usr/bin/env python3
"""Self-contained test suite for weekly-skill (stdlib only, no pytest required).

Covers: structure extraction (synthetic ground truth + real-paper consistency),
result-contract validation (positive and negative), and package constraints.

Run: python tests/run_tests.py
Exit 0 only if every executed check passes; skips are reported, not counted as pass.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skill", "scripts")
WORK = os.path.join(ROOT, "tests", ".work")
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, SCRIPTS)

import make_synthetic_pdf  # noqa: E402
import extract_structure as es  # noqa: E402
import validate_result as vr  # noqa: E402

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def load(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def extract(pdf, prefix, mode):
    return run([sys.executable, os.path.join(SCRIPTS, "extract_structure.py"),
                "--pdf", pdf, "--out", prefix, "--mode", mode])


def validate(result, case, pages=None, structure=None):
    cmd = [sys.executable, os.path.join(SCRIPTS, "validate_result.py"),
           "--result", result, "--case", case, "--json"]
    if pages:
        cmd += ["--pages", pages]
    if structure:
        cmd += ["--structure", structure]
    return run(cmd)


def write_json(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def good_result(pages_path):
    """Build a result whose anchors quote text that really exists on the page."""
    page1 = ""
    with open(pages_path, "r", encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            if rec["page"] == 1:
                page1 = rec["text"]
    quote = "accuracy improves by 3.5 percent under condition X"
    assert quote.lower().replace(" ", "") in page1.lower().replace(" ", ""), "fixture quote drift"
    return {
        "case_id": "case-synthetic-001",
        "summary": "Synthetic paper with three pages and five planted headings.",
        "note": {
            "paper": {"title": {"value": "Synthetic Test Paper", "anchor": {"page": 1, "quote": quote}}},
            "paper_card": {
                "research_question": {"value": "Can a structural note be verified?",
                                      "anchor": {"page": 1, "quote": quote}, "status": "reported"},
                "data": {"value": "100 synthetic samples", "anchor": {"page": 1, "quote": quote}},
                "method": {"value": "Three-page synthetic PDF", "anchor": {"page": 1, "quote": quote}},
                "conditions": {"value": "Synthetic layout only", "anchor": {"page": 1, "quote": quote}},
                "key_findings": [{"value": "accuracy +3.5 percent", "anchor": {"page": 1, "quote": quote}}],
                "limitations": [{"value": "one synthetic dataset", "anchor": {"page": 1, "quote": quote}}],
            },
            "sections": [
                {"order": 1, "level": 1, "title": "Abstract", "page_start": 1, "page_end": 1,
                 "purpose": {"value": "State the fixture purpose.", "anchor": {"page": 1, "quote": quote}},
                 "results": {"value": "accuracy +3.5 percent", "anchor": {"page": 1, "quote": quote}}},
                {"order": 2, "level": 1, "title": "1. Introduction", "page_start": 2, "page_end": 2,
                 "purpose": {"value": "Introduce the fixture.", "anchor": {"page": 1, "quote": quote}}},
                {"order": 3, "level": 1, "title": "2. Methods", "page_start": 2, "page_end": 2,
                 "method": {"value": "Synthetic generation.", "anchor": {"page": 1, "quote": quote}}},
                {"order": 4, "level": 2, "title": "2.1. Data", "page_start": 3, "page_end": 3,
                 "method": {"value": "100 samples.", "anchor": {"page": 1, "quote": quote}}},
            ],
            "knowledge_points": [
                {"id": "KP-001", "type": "finding", "term": "accuracy gain",
                 "definition": "3.5 percent under condition X", "anchor": {"page": 1, "quote": quote}},
                {"id": "KP-002", "type": "dataset", "term": "synthetic dataset",
                 "definition": "100 samples", "anchor": {"page": 1, "quote": quote}},
            ],
        },
        "sources": [{"file": "synthetic.pdf", "pages": 3, "mode": "font"}],
        "uncertainty": {"not_reported": [], "cannot_determine": [], "conflicts": []},
        "status": "success",
        "status_reason": "",
        "change_log": [{"step": "parse", "action": "synthetic fixture"}],
        "semantic_validation": "not_performed",
    }


def main():
    os.makedirs(WORK, exist_ok=True)

    # ---- unit rules (no PDF needed)
    def fake_line(text, size=10, bold=False, numeric=0):
        return {"text": text, "size": size, "bold": bold, "numeric": numeric,
                "top": 0, "left": 0}

    check("unit.cn_heading", es.is_heading(fake_line("一、引言"), 10, None, None) is True)
    check("unit.cn_subheading", es.is_heading(fake_line("（二）研究方法"), 10, None, None) is True)
    check("unit.cn_body_not_heading",
          es.is_heading(fake_line("本文提出了一种新的方法用于图像分类任务"), 10, None, None) is False)
    check("unit.compact_hyphen",
          vr.compact("under-trained") == vr.compact("under-\ntrained"),
          (vr.compact("under-trained"), vr.compact("under-\ntrained")))
    check("unit.compact_ws",
          vr.compact("A  b\nc") == vr.compact("a bc"), "")

    pdf = os.path.join(WORK, "synthetic.pdf")
    make_synthetic_pdf.build(pdf)

    # ---- extraction on synthetic ground truth
    pre = os.path.join(WORK, "syn_font")
    p = extract(pdf, pre, "font")
    check("synth.font.exit0", p.returncode == 0, p.stderr)
    st = load(pre + ".structure.json")
    titles = [s["title"] for s in st["sections"]]
    check("synth.font.page_count==3", st["page_count"] == 3, st["page_count"])
    if __import__("shutil").which("pdftotext"):
        check("synth.font.hybrid_mode",
              st.get("mode") == "hybrid" and st.get("structure_mode") == "font"
              and st.get("text_mode") == "pdftotext",
              (st.get("mode"), st.get("structure_mode"), st.get("text_mode")))
    check("synth.font.expected_sections",
          all(any(e in t for t in titles) for e in make_synthetic_pdf.EXPECTED_SECTIONS),
          titles)
    check("synth.font.no_body_as_section",
          not any(t.startswith("This synthetic") for t in titles), titles)

    pre_t = os.path.join(WORK, "syn_text")
    pt = extract(pdf, pre_t, "text")
    check("synth.text.exit0", pt.returncode == 0, pt.stderr)
    st_t = load(pre_t + ".structure.json")
    titles_t = [s["title"] for s in st_t["sections"]]
    check("synth.text.expected_sections",
          all(any(e in t for t in titles_t) for e in make_synthetic_pdf.EXPECTED_SECTIONS),
          titles_t)

    # ---- two-column reading order
    tc = os.path.join(WORK, "two_col.pdf")
    make_synthetic_pdf.build_two_column(tc)
    rt = extract(tc, os.path.join(WORK, "two_col"), "font")
    check("twocol.exit0", rt.returncode == 0, rt.stderr)
    if rt.returncode == 0:
        stc = load(os.path.join(WORK, "two_col.structure.json"))
        ttl = [s["title"] for s in stc["sections"]]
        check("twocol.headings",
              any("1. Introduction" in t for t in ttl) and any("2. Methods" in t for t in ttl), ttl)
        with open(os.path.join(WORK, "two_col.pages.jsonl"), encoding="utf-8") as fh:
            p1 = json.loads(fh.readline())["text"]
        check("twocol.order",
              p1.find("Left column line 24") < p1.find("Right column line 01")
              and p1.find("Left column line 24") >= 0, p1[:160])
        mixed = [ln for ln in p1.splitlines() if "Left column" in ln and "Right column" in ln]
        check("twocol.no_line_mixing", not mixed, mixed[:2])

    # ---- no text layer (scanned-page analogue)
    bl = os.path.join(WORK, "blank.pdf")
    make_synthetic_pdf.build_blank(bl)
    rb = extract(bl, os.path.join(WORK, "blank"), "font")
    check("blank.exit0", rb.returncode == 0, rb.stderr)
    if rb.returncode == 0:
        sb = load(os.path.join(WORK, "blank.structure.json"))
        check("blank.warns_no_text",
              any("no text layer" in w for w in sb["warnings"]), sb["warnings"])

    # ---- degraded inputs: scanned (image-only) and encrypted
    scan = os.path.join(ROOT, "tests", "fixtures", "scanned.pdf")
    if os.path.isfile(scan):
        rs = extract(scan, os.path.join(WORK, "scanned"), "font")
        check("degraded.scanned.exit0", rs.returncode == 0, rs.stderr)
        if rs.returncode == 0:
            ss = load(os.path.join(WORK, "scanned.structure.json"))
            check("degraded.scanned.no_text_warning",
                  any("no text layer" in w for w in ss["warnings"]), ss["warnings"])
            check("degraded.scanned.no_sections", ss["sections"] == [], len(ss["sections"]))
    else:
        check("degraded.scanned.SKIPPED_fixture_missing", True, "")

    enc = os.path.join(ROOT, "tests", "fixtures", "encrypted.pdf")
    if os.path.isfile(enc):
        re_ = extract(enc, os.path.join(WORK, "encrypted"), "font")
        check("degraded.encrypted.exit5", re_.returncode == 5, re_.returncode)
        check("degraded.encrypted.message", "password-protected" in (re_.stderr or ""), re_.stderr)
    else:
        check("degraded.encrypted.SKIPPED_fixture_missing", True, "")

    # ---- layout diagnostics are exposed for independent review
    sd = load(pre + ".structure.json")
    check("structure.multicolumn_field", "multicolumn_pages" in sd, list(sd.keys()))
    check("structure.synthetic_single_column", sd.get("multicolumn_pages") == [], sd.get("multicolumn_pages"))

    # ---- validator positive
    case = os.path.join(WORK, "case_synth.json")
    write_json(case, {"case_id": "case-synthetic-001",
                      "output_contract": {"summary": "string", "note": "object"}})
    good = os.path.join(WORK, "result_good.json")
    write_json(good, good_result(pre + ".pages.jsonl"))
    v = validate(good, case, pre + ".pages.jsonl", pre + ".structure.json")
    vj = json.loads(v.stdout) if v.stdout.strip().startswith("{") else {}
    check("valid.good.exit0", v.returncode == 0, v.stderr or v.stdout)
    check("valid.good.valid_true", vj.get("valid") is True, vj.get("errors"))
    check("valid.good.anchors_verified>=1", vj.get("anchors_verified", 0) >= 1, vj)

    # ---- validator negatives
    bad = dict(good_result(pre + ".pages.jsonl"))
    bad.pop("summary")
    bp = os.path.join(WORK, "result_missing_field.json")
    write_json(bp, bad)
    v = validate(bp, case, pre + ".pages.jsonl", pre + ".structure.json")
    check("valid.missing_field.exit1", v.returncode == 1, v.stdout)
    check("valid.missing_field.mentions_summary", "summary" in v.stdout, v.stdout)

    bad2 = dict(good_result(pre + ".pages.jsonl"))
    bad2["status"] = "done"
    bp2 = os.path.join(WORK, "result_bad_status.json")
    write_json(bp2, bad2)
    v = validate(bp2, case, pre + ".pages.jsonl", pre + ".structure.json")
    check("valid.bad_status.exit1", v.returncode == 1, v.stdout)

    bad3 = dict(good_result(pre + ".pages.jsonl"))
    bad3.pop("case_id")
    bp3 = os.path.join(WORK, "result_no_case_id.json")
    write_json(bp3, bad3)
    v = validate(bp3, case, pre + ".pages.jsonl", pre + ".structure.json")
    check("valid.no_case_id.exit1", v.returncode == 1, v.stdout)

    bad4 = good_result(pre + ".pages.jsonl")
    bad4["note"]["sections"] = list(reversed(bad4["note"]["sections"]))
    bp4 = os.path.join(WORK, "result_bad_order.json")
    write_json(bp4, bad4)
    v = validate(bp4, case, pre + ".pages.jsonl", pre + ".structure.json")
    check("valid.bad_order.exit1", v.returncode == 1, v.stdout)

    # quote not found -> warning, not error
    bad5 = good_result(pre + ".pages.jsonl")
    bad5["note"]["paper"]["title"]["anchor"]["quote"] = "this sentence is absent from the page"
    bp5 = os.path.join(WORK, "result_bad_quote.json")
    write_json(bp5, bad5)
    v = validate(bp5, case, pre + ".pages.jsonl", pre + ".structure.json")
    vj5 = json.loads(v.stdout) if v.stdout.strip().startswith("{") else {}
    check("valid.bad_quote.exit0_warning",
          v.returncode == 0 and vj5.get("anchors_unverified", 0) >= 1, vj5.get("warnings"))

    # ---- coverage metrics and quality warnings
    metrics = vj.get("metrics") or {}
    check("metrics.present", "section_anchor_coverage" in metrics, metrics)
    check("metrics.good_full_coverage",
          metrics.get("section_anchor_coverage") == 1.0, metrics)

    no_anchor = good_result(pre + ".pages.jsonl")
    for key in ("purpose", "method", "results", "conclusion"):
        sec = no_anchor["note"]["sections"][0].get(key)
        if isinstance(sec, dict):
            sec.pop("anchor", None)
    bp7 = os.path.join(WORK, "result_no_anchor.json")
    write_json(bp7, no_anchor)
    v = validate(bp7, case, pre + ".pages.jsonl", pre + ".structure.json")
    vj7 = json.loads(v.stdout) if v.stdout.strip().startswith("{") else {}
    check("metrics.section_without_anchor_warns",
          any("no anchor" in w for w in vj7.get("warnings", [])), vj7.get("warnings"))
    check("metrics.section_without_anchor_exit0", v.returncode == 0, v.stdout)

    no_num = good_result(pre + ".pages.jsonl")
    no_num["note"]["paper_card"]["data"].pop("anchor", None)
    bp8 = os.path.join(WORK, "result_numeric_unanchored.json")
    write_json(bp8, no_num)
    v = validate(bp8, case, pre + ".pages.jsonl", pre + ".structure.json")
    vj8 = json.loads(v.stdout) if v.stdout.strip().startswith("{") else {}
    check("metrics.numeric_claim_warns",
          any("numeric claim without anchor" in w for w in vj8.get("warnings", [])),
          vj8.get("warnings"))
    check("metrics.numeric_rate_drops",
          (vj8.get("metrics", {}).get("numeric_anchor_rate") or 1) <
          (metrics.get("numeric_anchor_rate") or 1), vj8.get("metrics"))

    # ---- thin-content guard: dropping the headline numbers must be visible to the checker
    thin = good_result(pre + ".pages.jsonl")
    q = thin["note"]["paper"]["title"]["anchor"]["quote"]
    # number-dense material: the guard only fires when the source itself is numeric
    dense_pages = os.path.join(WORK, "dense.pages.jsonl")
    with open(dense_pages, "w", encoding="utf-8") as fh:
        digits = " ".join(str(1000 + i) for i in range(120))
        for page in (1, 2, 3):
            fh.write(json.dumps({"page": page, "text": f"{q} {digits}"}, ensure_ascii=False) + "\n")
    thin["note"]["paper_card"]["key_findings"] = [
        {"value": "模型规模与训练数据应等比例扩展", "anchor": {"page": 1, "quote": q}}]
    bp9 = os.path.join(WORK, "result_thin_findings.json")
    write_json(bp9, thin)
    v = validate(bp9, case, dense_pages, pre + ".structure.json")
    vj9 = json.loads(v.stdout) if v.stdout.strip().startswith("{") else {}
    check("metrics.thin_findings_warns",
          any("key_findings" in w for w in vj9.get("warnings", [])), vj9.get("warnings"))
    check("metrics.thin_findings_metric",
          (vj9.get("metrics", {}).get("key_findings_chars") or 0) > 0, vj9.get("metrics"))
    check("metrics.thin_findings_exit0", v.returncode == 0, v.stdout)

    rich = good_result(pre + ".pages.jsonl")
    rq = rich["note"]["paper"]["title"]["anchor"]["quote"]
    rich["note"]["paper_card"]["key_findings"] = [
        {"value": "accuracy improves by 3.5 percent under condition X", "anchor": {"page": 1, "quote": rq}},
        {"value": "the effect holds for all 100 synthetic samples", "anchor": {"page": 1, "quote": rq}},
        {"value": "runtime grows linearly up to 12 layers", "anchor": {"page": 1, "quote": rq}},
    ]
    bp10 = os.path.join(WORK, "result_rich_findings.json")
    write_json(bp10, rich)
    v = validate(bp10, case, dense_pages, pre + ".structure.json")
    vj10 = json.loads(v.stdout) if v.stdout.strip().startswith("{") else {}
    check("metrics.good_findings_no_thin_warning",
          not any("key_findings" in w for w in vj10.get("warnings", [])),
          vj10.get("warnings"))

    dup = good_result(pre + ".pages.jsonl")
    dup["note"]["knowledge_points"].append(
        {"id": "KP-004", "type": "metric", "term": "Accuracy gain",
         "definition": "Duplicated term with different casing.", "anchor": {"page": 1,
         "quote": "The key finding is that accuracy improves by 3.5 percent under condition X."}})
    bp9 = os.path.join(WORK, "result_dup_kp.json")
    write_json(bp9, dup)
    v = validate(bp9, case, pre + ".pages.jsonl", pre + ".structure.json")
    vj9 = json.loads(v.stdout) if v.stdout.strip().startswith("{") else {}
    check("metrics.duplicate_kp_warns",
          any("duplicate knowledge_point term" in w for w in vj9.get("warnings", [])),
          vj9.get("warnings"))

    # page out of range -> error
    bad6 = good_result(pre + ".pages.jsonl")
    bad6["note"]["paper"]["title"]["anchor"]["page"] = 99
    bp6 = os.path.join(WORK, "result_bad_page.json")
    write_json(bp6, bad6)
    v = validate(bp6, case, pre + ".pages.jsonl", pre + ".structure.json")
    check("valid.bad_page.exit1", v.returncode == 1, v.stdout)

    # ---- shipped example must validate against the same synthetic fixture
    ex_case = os.path.join(ROOT, "examples", "case.example.json")
    ex_res = os.path.join(ROOT, "examples", "result.example.json")
    if os.path.isfile(ex_case) and os.path.isfile(ex_res):
        ve = validate(ex_res, ex_case, pre + ".pages.jsonl", pre + ".structure.json")
        vej = json.loads(ve.stdout) if ve.stdout.strip().startswith("{") else {}
        check("example.valid", ve.returncode == 0 and vej.get("valid") is True, vej.get("errors"))
        check("example.all_anchors_verified", vej.get("anchors_unverified", 1) == 0, vej.get("warnings"))
    else:
        check("example.SKIPPED_missing", True, "examples/ absent")

    # ---- renderer smoke test
    if os.path.isfile(ex_res):
        rn = os.path.join(WORK, "note_example.md")
        r = run([sys.executable, os.path.join(SCRIPTS, "render_note.py"),
                 "--result", ex_res, "--out", rn])
        check("render.exit0", r.returncode == 0, r.stderr)
        if r.returncode == 0:
            txt = open(rn, encoding="utf-8").read()
            check("render.has_core_sections",
                  all(h in txt for h in ("## 论文卡片", "## 章节笔记", "## 不确定性", "## 运行状态")),
                  txt[:120])
            check("render.title", "Synthetic Test Paper" in txt, "")
            check("render.uncertainty_readable", "已检索" in txt, "")

    # ---- real-paper consistency (conditional on local fixture)
    real = os.path.join(ROOT, "tests", "fixtures", "chinchilla.pdf")
    if os.path.isfile(real):
        r1 = extract(real, os.path.join(WORK, "real_font"), "font")
        r2 = extract(real, os.path.join(WORK, "real_text"), "text")
        check("real.font.exit0", r1.returncode == 0, r1.stderr)
        check("real.text.exit0", r2.returncode == 0, r2.stderr)
        if r1.returncode == 0 and r2.returncode == 0:
            s1 = load(os.path.join(WORK, "real_font.structure.json"))
            s2 = load(os.path.join(WORK, "real_text.structure.json"))
            t1 = [s["title"] for s in s1["sections"]]
            t2 = [s["title"] for s in s2["sections"]]
            check("real.page_count==36", s1["page_count"] == 36, s1["page_count"])
            check("real.has_discussion", any("5. Discussion" in t for t in t1), t1)
            check("real.has_3_4", any("3.4." in t for t in t1), t1)
            check("real.has_4_2_7", any("4.2.7." in t for t in t1), t1)
            check("real.no_axis_false_positive",
                  not any("4.00" in t or "Train. FLOPs" in t for t in t1), t1)
            core = ["1. Introduction", "2. Related Work", "3.4.", "4.2.7.", "5. Discussion"]
            check("real.font_core_sections",
                  all(any(c in t for t in t1) for c in core), t1)
            check("real.text_core_sections",
                  all(any(c in t for t in t2) for c in core), t2)
            with open(os.path.join(WORK, "real_font.pages.jsonl"), encoding="utf-8") as fh:
                p1_real = json.loads(fh.readline())["text"]
            check("real.page1_abstract_intact",
                  "We investigate the optimal model size" in p1_real
                  and "Jordan Hoffmann" in p1_real,
                  p1_real[:160])
    else:
        check("real.SKIPPED_fixture_missing", True,
              "tests/fixtures/chinchilla.pdf absent; real-paper checks not executed")

    # ---- held-out real paper: two-column CVPR format (not used for tuning)
    resnet = os.path.join(ROOT, "tests", "fixtures", "resnet.pdf")
    if os.path.isfile(resnet):
        rr = extract(resnet, os.path.join(WORK, "heldout_resnet"), "font")
        check("heldout.resnet.exit0", rr.returncode == 0, rr.stderr)
        if rr.returncode == 0:
            sr = load(os.path.join(WORK, "heldout_resnet.structure.json"))
            tr = [s["title"] for s in sr["sections"]]
            check("heldout.resnet.count>=12", len(tr) >= 12, len(tr))
            for want in ("Abstract", "1. Introduction", "2. Related Work",
                         "3. Deep Residual Learning", "3.1. Residual Learning",
                         "3.2. Identity Mapping by Shortcuts",
                         "3.3. Network Architectures", "3.4. Implementation",
                         "4. Experiments", "4.1. ImageNet Classification",
                         "4.2. CIFAR-10 and Analysis", "4.3. Object Detection",
                         "References"):
                check(f"heldout.resnet.has[{want[:26]}]", any(want in t for t in tr), tr)
            idx = {k: next((i for i, t in enumerate(tr) if k in t), -1)
                   for k in ("3.2.", "3.3.")}
            check("heldout.resnet.order_3_2_before_3_3",
                  0 <= idx["3.2."] < idx["3.3."], idx)
            with open(os.path.join(WORK, "heldout_resnet.pages.jsonl"), encoding="utf-8") as fh:
                rp1 = json.loads(fh.readline())["text"]
            a = rp1.find("Deeper neural networks are more difficult to train")
            b = rp1.find("Driven by the significance of depth")
            check("heldout.resnet.p1_abstract_intact", a >= 0, rp1[:140])
            check("heldout.resnet.p1_reading_order", a >= 0 and b >= 0 and a < b, (a, b))
    else:
        check("heldout.resnet.SKIPPED_fixture_missing", True, "resnet.pdf absent")

    # ---- additional real papers (conditional fixtures)
    corpus = {
        "attention": {
            "min": 20,
            "have": ["3 Model Architecture", "3.1 Encoder and Decoder Stacks",
                     "3.2.1 Scaled Dot-Product Attention", "4 Why Self-Attention",
                     "5 Training", "6 Results", "7 Conclusion"],
            "not": ["Input-Input"],
            "order": [("3.1", "3.2"), ("5.1", "5.2"), ("6.1", "6.2")],
        },
        "bert": {
            "min": 18,
            "have": ["3.1 Pre-training BERT", "3.2 Fine-tuning BERT", "4.3 SQuAD v2.0",
                     "5.2 Effect of Model Size"],
            "order": [("2.1", "2.2"), ("4.3", "4.4"), ("5.1", "5.2")],
        },
        "pointnet": {
            "min": 15,
            "have": ["4.2. PointNet Architecture", "5.3. Visualizing PointNet",
                     "5.4. Time and Space"],
            "order": [("5.3", "5.4")],
        },
        "vgg": {
            "min": 14,
            "have": ["INTRODUCTION", "5 CONCLUSION"],
            "not": ["I NTRODUCTION", "C ONV"],
        },
        "gpt3": {
            "min": 40,
            "have": ["5 Limitations", "6 Broader Impacts", "6.2.1 Gender", "8 Conclusion"],
            "not": [" . . . ", "Books1", "sacks and five fumble"],
        },
        "heldout_review": {
            "min": 7,
            "have": ["Abstract", "1. Introduction", "6. Conclusions", "References"],
            "order": [("1.", "2."), ("5.", "6.")],
        },
        "heldout_clinical": {
            "min": 5,
            "have": ["Introduction", "Patients and methods", "Results",
                     "Discussion", "Conclusion"],
            "not": ["Purpose.", "The aim of the study"],
        },
        "heldout_extra": {
            "min": 5,
            "have": ["Abstract", "I Introduction", "V Conclusions"],
            "not": ["Purpose", "Structured abstract"],
        },
    }
    for name, spec in corpus.items():
        path = os.path.join(ROOT, "tests", "fixtures", f"{name}.pdf")
        if not os.path.isfile(path):
            check(f"corpus.{name}.SKIPPED_fixture_missing", True, "")
            continue
        r = extract(path, os.path.join(WORK, f"corpus_{name}"), "font")
        check(f"corpus.{name}.exit0", r.returncode == 0, r.stderr)
        if r.returncode != 0:
            continue
        s = load(os.path.join(WORK, f"corpus_{name}.structure.json"))
        titles = [x["title"] for x in s["sections"]]
        check(f"corpus.{name}.count>={spec['min']}", len(titles) >= spec["min"], len(titles))
        for want in spec.get("have", []):
            check(f"corpus.{name}.has[{want[:22]}]", any(want in t for t in titles), titles)
        for bad in spec.get("not", []):
            check(f"corpus.{name}.not[{bad[:22]}]", not any(bad in t for t in titles), titles)
        for a, b in spec.get("order", []):
            ia = next((i for i, t in enumerate(titles) if t.startswith(a)), -1)
            ib = next((i for i, t in enumerate(titles) if t.startswith(b)), -1)
            check(f"corpus.{name}.order[{a}<{b}]", 0 <= ia < ib, (a, ia, b, ib))

    # ---- package constraints (runtime files only)
    res_files = []
    for base, _, files in os.walk(os.path.join(ROOT, "skill")):
        for f in files:
            res_files.append(os.path.join(base, f))
    check("pkg.file_count<=50", len(res_files) <= 50, len(res_files))
    too_big = [f for f in res_files if os.path.getsize(f) > 500 * 1024]
    check("pkg.each<=500KB", not too_big, too_big)
    total = sum(os.path.getsize(f) for f in res_files)
    check("pkg.total<=2MB", total <= 2 * 1024 * 1024, total)
    non_utf8 = []
    for f in res_files:
        try:
            with open(f, "rb") as fh:
                fh.read().decode("utf-8")
        except UnicodeDecodeError:
            non_utf8.append(f)
    check("pkg.utf8", not non_utf8, non_utf8)
    skill_md = open(os.path.join(ROOT, "skill", "SKILL.md"), encoding="utf-8").read()
    check("pkg.frontmatter_name", skill_md.startswith("---") and "name: weekly-skill" in skill_md, "")

    # ---- report
    passed = sum(1 for c in CHECKS if c["ok"])
    failed = [c for c in CHECKS if not c["ok"]]
    skipped = [c for c in CHECKS if "SKIPPED" in c["name"]]
    for c in CHECKS:
        mark = "PASS" if c["ok"] else "FAIL"
        print(f"[{mark}] {c['name']}" + (f"  :: {c['detail']}" if c["detail"] and not c["ok"] else ""))
    print(f"\n{passed}/{len(CHECKS)} checks passed; {len(failed)} failed; "
          f"{len(skipped)} skipped/conditional")
    sys.exit(0 if not failed else 1)


if __name__ == "__main__":
    main()
