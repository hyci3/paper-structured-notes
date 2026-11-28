#!/usr/bin/env python3
"""Render a human-readable Markdown note from result.json (stdlib only).

Usage: python render_note.py --result result.json --out note.md
Exit 0 on success; 2 on unreadable/invalid input.
"""
from __future__ import annotations

import argparse
import json
import sys


def cell(value) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return text.replace("|", "\\|").replace("\n", " ").strip()


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--result", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    try:
        with open(args.result, "r", encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read result: {exc}", file=sys.stderr)
        sys.exit(2)

    note = doc.get("note") or {}
    paper = note.get("paper") or {}
    card = note.get("paper_card") or {}
    sections = note.get("sections") or []
    kps = note.get("knowledge_points") or []
    unc = doc.get("uncertainty") or {}
    sources = doc.get("sources") or []

    def value_of(item):
        if isinstance(item, dict):
            return item.get("value", item.get("status", ""))
        return item

    out = []
    title = value_of(paper.get("title")) or doc.get("case_id", "Untitled")
    out.append(f"# {title}\n")
    out.append("> 由 result.json 渲染；结构校验不等于语义正确。\n")

    out.append("## 元信息\n")
    out.append(f"- 案例：{doc.get('case_id', '')}")
    out.append(f"- 年份/出处：{cell(value_of(paper.get('venue_year')))}")
    if sources:
        src = sources[0]
        out.append(f"- 解析：{src.get('mode', '')}（{src.get('pages', '?')} 页，{src.get('file', '')}）")
    out.append("")

    out.append("## 论文卡片\n")
    out.append("| 字段 | 内容 | 状态 |")
    out.append("|---|---|---|")
    labels = [("research_question", "研究问题"), ("data", "数据"), ("method", "方法"),
              ("conditions", "前提条件"), ("key_findings", "主要发现"), ("limitations", "局限")]
    for key, label in labels:
        item = card.get(key)
        if isinstance(item, list):
            text = "；".join(cell(value_of(x)) for x in item)
        elif isinstance(item, dict):
            text = cell(value_of(item))
        else:
            text = cell(item or "")
        status = item.get("status", "") if isinstance(item, dict) else ""
        out.append(f"| {label} | {text} | {status} |")
    out.append("")

    out.append("## 章节笔记（按原文顺序）\n")
    for sec in sections:
        if not isinstance(sec, dict):
            continue
        head = f"### {sec.get('title', '')}（p.{sec.get('page_start', '?')}–{sec.get('page_end', '?')}）"
        out.append(head)
        for key, label in (("purpose", "目的"), ("method", "方法"),
                           ("results", "结果"), ("conclusion", "结论")):
            out.append(f"- {label}：{cell(value_of(sec.get(key)))}")
        if sec.get("links_to_prev"):
            out.append(f"- 承接：{cell(sec['links_to_prev'])}")
        out.append("")

    if kps:
        out.append("## 知识点\n")
        out.append("| ID | 术语 | 类型 | 定义 |")
        out.append("|---|---|---|---|")
        for kp in kps:
            if isinstance(kp, dict):
                out.append(f"| {cell(kp.get('id'))} | {cell(kp.get('term'))} | "
                           f"{cell(kp.get('type'))} | {cell(kp.get('definition'))} |")
        out.append("")

    out.append("## 不确定性\n")
    for key, label in (("not_reported", "未报告"), ("cannot_determine", "无法判断"),
                       ("conflicts", "冲突"), ("out_of_scope", "超出范围")):
        items = unc.get(key) or []
        if not items:
            out.append(f"- {label}：无")
            continue
        out.append(f"- {label}：")
        for it in items:
            out.append(f"  - {cell(it)}")
    out.append("")

    out.append("## 运行状态\n")
    out.append(f"- status：{doc.get('status', '')}")
    if doc.get("status_reason"):
        out.append(f"- 说明：{cell(doc['status_reason'])}")
    out.append(f"- 语义复核：{doc.get('semantic_validation', 'not_performed')}")

    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out).rstrip() + "\n")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
