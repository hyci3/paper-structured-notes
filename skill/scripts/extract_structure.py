#!/usr/bin/env python3
"""Deterministic PDF structure extraction for weekly-skill.

Outputs (next to --out prefix):
  <out>.structure.json : page_count, mode, body_size, sections[], warnings[]
  <out>.pages.jsonl    : one JSON object per page: {"page": N, "text": "..."}

Tool priority: pdftohtml -xml (font-aware) -> pdftotext -layout (text heuristic).
Stdlib only. Exit codes: 0 ok, 2 usage error, 3 no parser available, 4 parse failure.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

NUM_TOKEN = re.compile(r"^[-+]?(?:\d[\d,]*)(?:\.\d+)?(?:[eE][-+]?\d+)?%?$")
NUM_HEAD = re.compile(r"^(\d+(?:\.\d+)*)\.\s+(\S.*)$")
NUM_HIER = re.compile(r"^(\d+(?:\.\d+)+)\s+(\S.*)$")
NUM_SPACE = re.compile(r"^(\d+)\s+([A-Z][^\n]*)$")
ROMAN_HEAD = re.compile(r"^([IVXLC]{1,6})\.?\s+(\S.*)$")
RUNIN = re.compile(r"^([A-Z][A-Za-z /&-]{2,42}?)\.\s+(\S.*)$")
CANON = re.compile(
    r"^(abstract|references|acknowledge?ments|appendix(?:\s+[A-Z0-9]+)?)\s*$", re.I)
CN_HEAD = re.compile(r"^([一二三四五六七八九十]+)[、.]\s*(\S.*)$")
CN_SUB = re.compile(r"^[（(]([一二三四五六七八九十]+)[）)]\s*(\S.*)$")
CAPTION = re.compile(r"^(figure|fig\.?|table|tab\.?|tbl\.?|图|表)\s*[\dIVX]", re.I)

HEADING_WORDS = {
    "introduction", "background", "related work", "related works", "method",
    "methods", "methodology", "materials", "materials and methods", "approach",
    "experiments", "experimental setup", "evaluation", "results", "analysis",
    "discussion", "conclusion", "conclusions", "limitations", "future work",
    "references", "appendix", "acknowledgments", "acknowledgements",
    "supplementary", "data availability", "ethics statement",
    # run-in heading phrases found in clinical/biomedical papers
    "patients and methods", "subjects and methods", "methods and materials",
    "participants", "measures", "procedure", "study design",
    "statistical analysis", "data analysis", "outcome measures",
    "aim", "objective", "objectives", "purpose",
    # Chinese headings (exact whole-line match)
    "摘要", "引言", "绪论", "背景", "相关工作", "研究方法", "方法", "材料与方法",
    "实验", "实验设置", "结果", "结果与分析", "讨论", "结论", "局限", "局限性",
    "参考文献", "附录", "致谢", "数据分析",
}


def die(msg: str, code: int) -> "None":
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(code)


def normalize_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def compact_norm(s: str) -> str:
    """Normalization used for quote verification: drop hyphen line breaks, all whitespace, lowercase."""
    s = s.replace("-\n", "").replace("-\r\n", "")
    s = re.sub(r"\s+", "", s)
    return s.lower()


def weighted_median(size_weight: dict) -> float:
    if not size_weight:
        return 0.0
    items = sorted((float(s), float(w)) for s, w in size_weight.items())
    total = sum(w for _, w in items)
    acc = 0.0
    for s, w in items:
        acc += w
        if acc >= total / 2.0:
            return s
    return items[-1][0]


def numeric_token_count(text: str) -> int:
    toks = re.split(r"[\s|]+", text.strip())
    n = 0
    for t in toks:
        t2 = t.strip("()[],;:.")
        if t2 and NUM_TOKEN.match(t2):
            n += 1
    return n


# ---------------------------------------------------------------- font mode

def parse_pdf2xml(xml_path: str) -> list:
    try:
        root = ET.parse(xml_path).getroot()
    except ET.ParseError as exc:
        die(f"cannot parse pdftohtml XML: {exc}", 4)
    # font ids are document-global; pdftohtml only emits newly used fontspecs per page
    global_fonts = {}
    for fs in root.iter("fontspec"):
        try:
            global_fonts[fs.get("id")] = float(fs.get("size", "0"))
        except (TypeError, ValueError):
            global_fonts[fs.get("id")] = 0.0
    pages = []
    for page in root.findall("page"):
        elements = []
        for t in page.findall("text"):
            txt = "".join(t.itertext())
            if not txt or not txt.strip():
                continue
            try:
                top = float(t.get("top", "0"))
                left = float(t.get("left", "0"))
                width = float(t.get("width", "0"))
            except (TypeError, ValueError):
                continue
            elements.append({
                "text": txt,
                "size": global_fonts.get(t.get("font"), 0.0),
                "bold": t.find("b") is not None,
                "top": top,
                "left": left,
                "width": width,
            })
        try:
            pw = float(page.get("width", "0"))
        except (TypeError, ValueError):
            pw = 0.0
        pages.append({"page": int(page.get("number", len(pages) + 1)),
                      "width": pw, "elements": elements})
    return pages


def column_boundary(page: dict) -> float:
    """Return the right-column left margin when the page has a two-column text layout, else 0."""
    lines = build_lines(page)
    width = page.get("width") or 0.0
    if not lines or width <= 0:
        return 0.0
    sizes = sorted(l["size"] for l in lines if l["size"] > 0)
    if not sizes:
        return 0.0
    med = sizes[len(sizes) // 2]
    lefts = sorted(
        l["left"] for l in lines
        if len(l["text"]) >= 30 and l["size"] <= med * 1.25
        and numeric_token_count(l["text"]) <= 1
        and len(re.findall(r"[A-Za-z]{2,}", l["text"])) >= 3
    )
    if len(lefts) < 12:
        return 0.0
    tol = max(12.0, width * 0.03)
    clusters = []
    for x in lefts:
        if clusters and x - clusters[-1][-1] <= tol:
            clusters[-1].append(x)
        else:
            clusters.append([x])
    big = [c for c in clusters if len(c) >= max(6, int(len(lefts) * 0.15))]
    if len(big) < 2:
        return 0.0
    centers = sorted(sum(c) / len(c) for c in big)
    left_margin = centers[0]
    for c in centers[1:]:
        if 0.40 * width <= c <= 0.75 * width and c - left_margin >= 0.25 * width:
            return c
    return 0.0


def page_is_multicolumn(page: dict) -> bool:
    return column_boundary(page) > 0


def ordered_lines(page: dict) -> list:
    """Lines in reading order: column-major on two-column pages, top-down otherwise."""
    lines = build_lines(page)
    boundary = column_boundary(page)
    if boundary:
        lines.sort(key=lambda l: (0 if l["left"] < boundary - 5 else 1, l["top"], l["left"]))
    else:
        lines.sort(key=lambda l: (l["top"], l["left"]))
    return lines


def build_lines(page: dict, stats: dict | None = None) -> list:
    """Cluster elements into visual lines, splitting y-bands at large horizontal gaps.

    The gap threshold adapts to the page's own gap distribution (multiples of the
    median), so justified single-column text is not split while a column gutter is.
    Multi-column pages are then ordered column-major (left column first), which is
    the correct reading order for section sequences.
    """
    els = sorted(page["elements"], key=lambda e: (e["top"], e["left"]))
    if not els:
        return []
    heights = [e["size"] for e in els if e["size"] > 0]
    tol = max(3.0, 0.5 * (sum(heights) / len(heights)) if heights else 4.0)
    width = page.get("width") or 0.0

    bands = []
    cur, cur_top = [], None
    for e in els:
        if cur_top is None or abs(e["top"] - cur_top) <= tol:
            cur.append(e)
            cur_top = e["top"] if cur_top is None else (cur_top + e["top"]) / 2.0
        else:
            bands.append(cur)
            cur = [e]
            cur_top = e["top"]
    if cur:
        bands.append(cur)

    gaps = []
    for band in bands:
        band = sorted(band, key=lambda e: e["left"])
        right = band[0]["left"] + band[0]["width"]
        for e in band[1:]:
            g = e["left"] - right
            if g > 0:
                gaps.append(g)
            right = max(right, e["left"] + e["width"])
    gaps.sort()
    median_gap = gaps[len(gaps) // 2] if gaps else 0.0
    gap_thresh = max(9.0, median_gap * 2.5, width * 0.012) if width else max(9.0, median_gap * 2.5)

    runs, split_bands = [], 0
    split_xs = []
    mid = width * 0.5 if width else 0.0
    for band in bands:
        band = sorted(band, key=lambda e: e["left"])
        run, run_right = [band[0]], band[0]["left"] + band[0]["width"]
        split_here = False
        for e in band[1:]:
            gap = e["left"] - run_right
            # split on a large gap, or whenever the run jumps from the left half
            # to the right half (column transition, even across a narrow gutter)
            crosses_mid = bool(width) and run_right < mid and e["left"] >= mid
            if gap > gap_thresh or crosses_mid:
                runs.append(run)
                run = [e]
                split_here = True
                split_xs.append(e["left"])
            else:
                run.append(e)
            run_right = max(run_right, e["left"] + e["width"])
        runs.append(run)
        if split_here:
            split_bands += 1

    is_multi = bool(width) and sum(
        1 for x in split_xs if abs(x - mid) < width * 0.18) >= 3

    if stats is not None:
        stats["split_bands"] = split_bands
        stats["is_multi"] = is_multi
        stats["gap_threshold"] = gap_thresh
        stats["median_gap"] = median_gap
    out = []
    for run in runs:
        run = sorted(run, key=lambda e: e["left"])
        text = normalize_ws(" ".join(e["text"] for e in run))
        if not text:
            continue
        out.append({
            "text": text,
            "size": max(e["size"] for e in run),
            "bold": any(e["bold"] for e in run),
            "top": min(e["top"] for e in run),
            "left": min(e["left"] for e in run),
            "right": max(e["left"] + e["width"] for e in run),
            "numeric": numeric_token_count(text),
        })

    out.sort(key=lambda l: (l["top"], l["left"]))
    return out


def heading_level(title: str) -> int:
    m = re.match(r"^(\d+(?:\.\d+)*)", title)
    if m:
        return m.group(1).count(".") + 1
    if CN_SUB.match(title):
        return 2
    return 1


def page_body_size(page: dict) -> float:
    sw = {}
    for e in page["elements"]:
        ch = len(e["text"].strip())
        if ch and e["size"] > 0:
            sw[e["size"]] = sw.get(e["size"], 0) + ch
    return weighted_median(sw)


def page_margins(lines: list, body: float, width: float) -> list:
    """Up to two dominant left margins of body-sized prose lines."""
    lefts = sorted(l["left"] for l in lines
                   if l["size"] <= body + 0.5 and len(l["text"]) >= 30)
    if not lefts:
        return []
    tol = max(12.0, width * 0.03) if width else 12.0
    clusters = []
    for x in lefts:
        if clusters and x - clusters[-1][-1] <= tol:
            clusters[-1].append(x)
        else:
            clusters.append([x])
    clusters.sort(key=len, reverse=True)
    return [sum(c) / len(c) for c in clusters[:2] if len(c) >= max(4, len(lefts) * 0.1)]


def repair_smallcaps(text: str) -> str:
    """Repair 'I NTRODUCTION' -> 'INTRODUCTION' artifacts from small-caps fonts."""
    prev = None
    out = text
    while prev != out:
        prev = out
        out = re.sub(r"\b([A-Z]) ([A-Z]{2,})", r"\1\2", out)
    return out


def valid_section_number(num: str) -> bool:
    parts = num.split(".")
    return len(parts) <= 4 and all(re.fullmatch(r"[1-9]\d*", p) for p in parts)


def title_starts_upper(title: str) -> bool:
    for ch in title:
        if ch.isalpha():
            return ch.isupper() or "\u4e00" <= ch <= "\u9fff"
    return False


def looks_like_prose(title: str) -> bool:
    """A sentence continuation inside a candidate title ('2. Models. We then ...')."""
    return re.search(r"\.\s+[a-z]", title) is not None


ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def roman_value(s: str) -> int:
    total = 0
    prev = 0
    for ch in reversed(s.upper()):
        v = ROMAN_VALUES.get(ch)
        if v is None:
            return 0
        total += -v if v < prev else v
        prev = max(prev, v)
    return total


def is_heading(line: dict, body: float, prev: dict | None, nxt: dict | None,
               margins: list | None = None, width: float = 0.0) -> bool:
    """Heading if numbering/canonical/vocabulary evidence holds; size alone is not enough."""
    text = line["text"].strip()
    if len(text) > 120:
        return False
    if not re.search(r"[A-Za-z\u4e00-\u9fff]", text):
        return False
    if line["numeric"] > 2:
        return False
    if CAPTION.match(text):
        return False
    if re.search(r"\b(Figure|Table)\s+[A-Z]?\.?\d+", text):
        return False
    if re.search(r"(?:\s\.\s){3,}", text) or re.search(r"\.{4,}", text):
        return False
    if text.endswith((".", ",", ";")) and len(text) > 40:
        return False

    near = True
    if margins and width:
        line_w = line.get("right", line["left"]) - line["left"]
        near = (min(abs(line["left"] - m) for m in margins) <= 30
                or abs((line["left"] + line_w / 2) - width / 2) <= 60)

    m = NUM_HEAD.match(text)
    if m:
        num, title = m.group(1), m.group(2).strip()
        if (valid_section_number(num) and int(num.split(".")[0]) <= 60
                and len(title.split()) <= 14 and near and title_starts_upper(title)
                and not looks_like_prose(title)
                and re.search(r"[A-Za-z]{2,}|[\u4e00-\u9fff]", title)):
            if "." in num or title.lower() in HEADING_WORDS or line["size"] >= body + 1.0 \
                    or line["bold"]:
                return True
    mh = NUM_HIER.match(text)
    if mh:
        num, title = mh.group(1), mh.group(2).strip()
        if (valid_section_number(num) and int(num.split(".")[0]) <= 60
                and len(title) >= 3 and len(title.split()) <= 14 and near
                and title_starts_upper(title)
                and re.search(r"[A-Za-z]{2,}|[\u4e00-\u9fff]", title)):
            return True
    m2 = NUM_SPACE.match(text)
    if m2:
        num, title = m2.group(1), m2.group(2).strip()
        if (valid_section_number(num) and int(num) <= 60 and len(text) <= 80
                and len(title.split()) <= 14 and near and title_starts_upper(title)
                and not looks_like_prose(title)
                and (line["size"] >= body + 1.5 or line["bold"])):
            return True
    mr = ROMAN_HEAD.match(text)
    if mr:
        num, title = mr.group(1), mr.group(2).strip()
        val = roman_value(num)
        if (1 <= val <= 60 and len(title) >= 3 and len(title.split()) <= 14 and near
                and title_starts_upper(title) and not looks_like_prose(title)
                and (line["size"] >= body + 1.0 or line["bold"])):
            return True
    if CN_HEAD.match(text) and len(text) <= 120:
        return True
    if CN_SUB.match(text) and len(text) <= 120:
        return True
    if CANON.match(text) and len(text) <= 60:
        return True
    low = text.lower()
    if low in HEADING_WORDS and len(text) <= 60 \
            and (line["size"] >= body + 1.0 or line["bold"]):
        return True
    return False


def detect_sections_font(pages: list, warnings: list) -> tuple:
    size_weight = {}
    total_chars = 0
    for p in pages:
        for e in p["elements"]:
            ch = len(e["text"].strip())
            if ch and e["size"] > 0:
                size_weight[e["size"]] = size_weight.get(e["size"], 0) + ch
                total_chars += ch
    body = weighted_median(size_weight)
    if body <= 0:
        warnings.append("body font size could not be estimated")
        body = 10.0

    sections = []
    for p in pages:
        raw = ordered_lines(p)
        page_chars = sum(len(l["text"]) for l in raw)
        if page_chars < 50:
            warnings.append(f"page {p['page']}: little or no text layer (chars={page_chars})")
        pbody = page_body_size(p) if page_chars >= 200 else body
        if pbody <= 0:
            pbody = body
        # join a bare section number line ("3") with the title line that follows it
        merged = []
        i = 0
        while i < len(raw):
            ln = raw[i]
            if (re.fullmatch(r"\d+(?:\.\d+)*\.?", ln["text"].strip())
                    and ln["size"] >= pbody - 0.5
                    and i + 1 < len(raw) and raw[i + 1]["size"] >= pbody - 0.5
                    and ln["size"] >= raw[i + 1]["size"] - 0.5
                    and len(raw[i + 1]["text"]) <= 80):
                nx = raw[i + 1]
                merged_text = f"{ln['text'].strip().rstrip('.')} {nx['text']}"
                merged.append({**nx,
                               "text": merged_text,
                               "top": ln["top"], "left": min(ln["left"], nx["left"]),
                               "size": max(ln["size"], nx["size"]),
                               "numeric": numeric_token_count(merged_text)})
                i += 2
                continue
            merged.append(ln)
            i += 1
        # split bold run-in headings that start a paragraph:
        # "Patients and methods. The study involved 173 patients ..."
        split = []
        for ln in merged:
            m = RUNIN.match(ln["text"].strip())
            if (m and ln["bold"] and len(m.group(2)) >= 30
                    and m.group(1).strip().lower() in HEADING_WORDS):
                split.append({**ln, "text": m.group(1).strip(), "numeric": 0, "runin": True})
                split.append({**ln, "text": m.group(2), "top": ln["top"] + 0.1, "bold": False})
                continue
            split.append(ln)
        lines = split
        # repair small-caps artifacts before heading tests: "V ERY D EEP" -> "VERY DEEP"
        lines = [{**ln, "text": repair_smallcaps(ln["text"])} for ln in lines]
        margins = page_margins(lines, pbody, p.get("width") or 0.0)
        for i, line in enumerate(lines):
            prev = lines[i - 1] if i > 0 else None
            nxt = lines[i + 1] if i + 1 < len(lines) else None
            if is_heading(line, pbody, prev, nxt, margins, p.get("width") or 0.0):
                # structured-abstract labels ("Purpose.", "Methods.") are not sections
                if line.get("runin") and sections and \
                        sections[-1]["title"].strip().lower() in ("abstract", "summary", "摘要"):
                    continue
                title = repair_smallcaps(line["text"].strip())
                sections.append({
                    "order": len(sections) + 1,
                    "level": heading_level(title),
                    "title": title,
                    "page": p["page"],
                    "_top": line["top"],
                })

    for i, s in enumerate(sections):
        s["page_start"] = s["page"]
        s["page_end"] = sections[i + 1]["page"] if i + 1 < len(sections) else pages[-1]["page"] if pages else s["page"]
        s.pop("_top", None)
    return body, sections


def page_text_of(page: dict) -> str:
    return "\n".join(l["text"] for l in ordered_lines(page))


def page_texts_font(pages: list) -> list:
    return [{"page": p["page"], "text": page_text_of(p)} for p in pages]


def merge_page_texts(font_pages: list, text_pages: list, warnings: list) -> list:
    """Per page: column-aware font text for multi-column pages, pdftotext text otherwise."""
    fmap = {p["page"]: p for p in font_pages}
    out = []
    multi = 0
    for tp in text_pages:
        fp = fmap.get(tp["page"])
        if fp is not None and page_is_multicolumn(fp):
            out.append({"page": tp["page"], "text": page_text_of(fp)})
            multi += 1
        else:
            out.append(tp)
    if multi:
        warnings.append(f"{multi} multi-column page(s): page text taken from column-aware font mode")
    return out


# ---------------------------------------------------------------- text mode

def page_texts_pdftotext(pdf: str, out_path: str) -> list:
    exe = shutil.which("pdftotext")
    if not exe:
        raise RuntimeError("pdftotext not found")
    proc = subprocess.run([exe, "-layout", "-enc", "UTF-8", pdf, out_path],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"pdftotext failed: {proc.stderr.strip()}")
    with open(out_path, "r", encoding="utf-8", errors="replace") as fh:
        raw = fh.read()
    chunks = raw.split("\f")
    if chunks and chunks[-1].strip() == "":
        chunks = chunks[:-1]
    return [{"page": i + 1, "text": c} for i, c in enumerate(chunks)]


def detect_sections_text(pages: list, warnings: list) -> list:
    sections = []
    for p in pages:
        lines = [ln.rstrip() for ln in p["text"].splitlines()]
        for i, ln in enumerate(lines):
            s = ln.strip()
            if not s or len(s) > 120:
                continue
            if numeric_token_count(s) > 2 or CAPTION.match(s):
                continue
            if re.search(r"\s{3,}", s) and numeric_token_count(s) > 0:
                continue
            if s.endswith((".", ",", ";")) and len(s) > 40:
                continue
            if not re.search(r"[A-Za-z\u4e00-\u9fff]", s):
                continue
            ok = False
            m = NUM_HEAD.match(s)
            if m and int(m.group(1).split(".")[0]) <= 60:
                ok = True
            mh = NUM_HIER.match(s)
            if mh and int(mh.group(1).split(".")[0]) <= 60:
                ok = True
            m2 = NUM_SPACE.match(s)
            if m2 and int(m2.group(1)) <= 60 and len(s) <= 80:
                ok = True
            if CN_HEAD.match(s) or CN_SUB.match(s):
                ok = True
            if CANON.match(s) and len(s) <= 60:
                ok = True
            if not ok and s.lower() in HEADING_WORDS and len(s) <= 60:
                nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
                ok = bool(nxt) and len(nxt) > len(s)
            if not ok:
                prev_s = lines[i - 1].strip() if i > 0 else ""
                nxt_s = lines[i + 1].strip() if i + 1 < len(lines) else ""
                ok = (2 <= len(s.split()) <= 8 and len(s) <= 50
                      and not any(ch.isdigit() for ch in s)
                      and len(prev_s) >= 60 and len(nxt_s) >= 60)
            if ok:
                nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
                if nxt and len(nxt) > len(s) * 4 and not s.endswith(":"):
                    pass
                sections.append({"order": len(sections) + 1,
                                 "level": heading_level(s),
                                 "title": s, "page": p["page"]})
    for i, s in enumerate(sections):
        s["page_start"] = s["page"]
        s["page_end"] = sections[i + 1]["page"] if i + 1 < len(sections) else pages[-1]["page"] if pages else s["page"]
    warnings.append("section detection used text heuristics (no font metadata)")
    return sections


# ---------------------------------------------------------------- main

def looks_encrypted(path: str, cap: int = 64 * 1024 * 1024) -> bool:
    """Cheap check for an /Encrypt dictionary; used only to explain a parse failure."""
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            head = fh.read(min(size, cap))
        return b"/Encrypt" in head
    except OSError:
        return False


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--out", required=True, help="output prefix")
    ap.add_argument("--mode", choices=["auto", "font", "text"], default="auto")
    ap.add_argument("--max-pages", type=int, default=0)
    args = ap.parse_args()

    if not os.path.isfile(args.pdf):
        die(f"PDF not found: {args.pdf}", 2)

    warnings = []
    mode = args.mode
    have_html = shutil.which("pdftohtml") is not None
    have_text = shutil.which("pdftotext") is not None
    if mode == "auto":
        mode = "font" if have_html else ("text" if have_text else "none")
    if mode == "font" and not have_html:
        warnings.append("pdftohtml unavailable; falling back to pdftotext")
        mode = "text"
    if mode == "text" and not have_text:
        die("no PDF parser available (pdftohtml/pdftotext)", 3)

    prefix = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(prefix) or ".", exist_ok=True)

    pages = []
    sections = []
    body = 0.0
    structure_mode = mode
    text_mode = mode
    if mode == "font":
        xml = prefix + ".pdf2xml.xml"
        cmd = ["pdftohtml", "-xml", "-i", "-q"]
        if args.max_pages > 0:
            cmd += ["-f", "1", "-l", str(args.max_pages)]
        cmd += [args.pdf, xml]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0 or not os.path.isfile(xml):
            warnings.append(f"pdftohtml failed ({proc.returncode}); falling back to pdftotext")
            mode = "text"
            structure_mode = "text"
        else:
            pages = parse_pdf2xml(xml)
            try:
                os.remove(xml)
            except OSError:
                pass
        if mode == "font":
            body, sections = detect_sections_font(pages, warnings)
            structure_mode = "font"
            # page text from pdftotext is more reliable for reading order than font-mode lines
            try:
                text_pages = page_texts_pdftotext(args.pdf, prefix + ".rawtext.txt")
                if args.max_pages > 0:
                    text_pages = text_pages[: args.max_pages]
                page_texts = merge_page_texts(pages, text_pages, warnings)
                text_mode = "pdftotext"
                mode = "hybrid"
            except RuntimeError as exc:
                warnings.append(f"pdftotext page text unavailable ({exc}); using font-derived text")
                page_texts = page_texts_font(pages)
                text_mode = "font"
    if mode == "text":
        try:
            page_texts = page_texts_pdftotext(args.pdf, prefix + ".rawtext.txt")
        except RuntimeError as exc:
            if looks_encrypted(args.pdf):
                die("PDF is password-protected; decrypt it first, or read pages with OCR/vision "
                    "and mark text-dependent claims cannot_determine", 5)
            die(str(exc), 4)
        if args.max_pages > 0:
            page_texts = page_texts[: args.max_pages]
        sections = detect_sections_text(page_texts, warnings)
        structure_mode = "text"
        text_mode = "pdftotext"

    pages_list = [{"page": p["page"], "text": p["text"]} for p in page_texts]
    page_count = len(pages_list)
    if page_count == 0:
        if looks_encrypted(args.pdf):
            die("PDF is password-protected; decrypt it first, or read pages with OCR/vision "
                "and mark text-dependent claims cannot_determine", 5)
        die("no pages extracted", 4)

    structure = {
        "pdf": os.path.basename(args.pdf),
        "mode": mode,
        "structure_mode": structure_mode,
        "text_mode": text_mode,
        "page_count": page_count,
        "body_size": body,
        "multicolumn_pages": [p["page"] for p in pages if page_is_multicolumn(p)],
        "sections": sections,
        "warnings": warnings,
    }

    prefix = os.path.abspath(args.out)
    tmp_s = prefix + ".structure.json.tmp"
    with open(tmp_s, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(structure, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp_s, prefix + ".structure.json")

    tmp_p = prefix + ".pages.jsonl.tmp"
    with open(tmp_p, "w", encoding="utf-8", newline="\n") as fh:
        for p in pages_list:
            fh.write(json.dumps(p, ensure_ascii=False) + "\n")
    os.replace(tmp_p, prefix + ".pages.jsonl")

    print(json.dumps({
        "mode": mode,
        "structure_mode": structure_mode,
        "text_mode": text_mode,
        "page_count": page_count,
        "body_size": body,
        "section_count": len(sections),
        "first_sections": [s["title"] for s in sections[:8]],
        "warnings": warnings[:6],
        "structure": prefix + ".structure.json",
        "pages": prefix + ".pages.jsonl",
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
