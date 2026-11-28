#!/usr/bin/env python3
"""Render a human-readable Markdown note from result.json (stdlib only).

Usage: python render_note.py --result result.json --out note.md
Exit 0 on success; 2 on unreadable/invalid input.
"""
from __future__ import annotations

import argparse
import json
import sys


def text_of(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return text_of(value.get("value", value.get("status", "")))
    if isinstance(value, list):
        return "；".join(text_of(v) for v in value)
    return str(value)


def cell(value) -> str:
    return text_of(value).replace("|", "\\|").replace("\n", " ").strip()


def describe_unc(item) -> str:
    if isinstance(item, str):
        return item
    if not isinstance(item, dict):
        return str(item)
    label = item.get("field") or item.get("item") or item.get("reason") or ""
    detail = item.get("note") or item.get("reason") or ""
    parts = [str(label)] if label else []
    if detail and detail != label:
        parts.append(str(detail))
    searched = item.get("searched")
    if searched:
        parts.append("已检索: " + "、".join(str(s) for s in searched))
    return " — ".join(parts) if parts else json.dumps(item, ensure_ascii=False)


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
    evidence = doc.get("evidence")

    out = []
    out.append(f"# {text_of(paper.get('title')) or doc.get('case_id', 'Untitled')}\n")
    out.append("> 由 result.json 渲染；结构校验不等于语义正确。\n")

    out.append("## 元信息\n")
    out.append(f"- 案例：{doc.get('case_id', '')}")
    authors = paper.get("authors")
    if authors:
        out.append(f"- 作者：{cell(authors)}")
    out.append(f"- 年份/出处：{cell(paper.get('venue_year'))}")
    ident = paper.get("identifier")
    if isinstance(ident, dict) and ident.get("value"):
        out.append(f"- 标识：{ident.get('type', '')} {ident.get('value')}")
    if sources:
        src = sources[0]
        out.append(f"- 解析：{src.get('mode', '')}（{src.get('pages', '?')} 页，{src.get('file', '')}）")
    out.append("")

    summary = doc.get("summary_zh") or doc.get("summary")
    if summary:
        out.append("## 摘要\n")
        out.append(cell(summary) + "\n")

    out.append("## 论文卡片\n")
    out.append("| 字段 | 内容 | 状态 |")
    out.append("|---|---|---|")
    labels = [("research_question", "研究问题"), ("data", "数据"), ("method", "方法"),
              ("conditions", "前提条件"), ("key_findings", "主要发现"), ("limitations", "局限")]
    for key, label in labels:
        item = card.get(key)
        status = item.get("status", "") if isinstance(item, dict) else ""
        out.append(f"| {label} | {cell(item)} | {status} |")
    out.append("")

    out.append("## 章节笔记（按原文顺序）\n")
    for sec in sections:
        if not isinstance(sec, dict):
            continue
        out.append(f"### {sec.get('title', '')}（p.{sec.get('page_start', '?')}–{sec.get('page_end', '?')}）")
        for key, label in (("purpose", "目的"), ("method", "方法"),
                           ("results", "结果"), ("conclusion", "结论")):
            out.append(f"- {label}：{cell(sec.get(key))}")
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

    if isinstance(evidence, list) and evidence:
        out.append("## 证据锚点\n")
        out.append("| # | 页码 | 引文 |")
        out.append("|---|---|---|")
        for i, ev in enumerate(evidence, 1):
            if isinstance(ev, dict):
                out.append(f"| {i} | p.{cell(ev.get('page'))} | {cell(ev.get('quote'))} |")
            elif isinstance(ev, str):
                out.append(f"| {i} |  | {cell(ev)} |")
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
            out.append(f"  - {describe_unc(it)}")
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
