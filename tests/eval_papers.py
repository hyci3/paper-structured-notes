"""Dev-only multi-paper evaluation harness for extract_structure.py.

Usage: python tests/eval_papers.py <pdf> [<pdf> ...]
Writes tests/.work/eval_report.json and prints a per-paper summary.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "skill", "scripts", "extract_structure.py")
WORK = os.path.join(ROOT, "tests", ".work", "eval")


def evaluate(pdf: str) -> dict:
    name = os.path.splitext(os.path.basename(pdf))[0]
    out = os.path.join(WORK, name)
    t0 = time.time()
    proc = subprocess.run([sys.executable, SCRIPT, "--pdf", pdf, "--out", out, "--mode", "auto"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    elapsed = round(time.time() - t0, 2)
    rec = {"paper": name, "rc": proc.returncode, "seconds": elapsed,
           "stderr": proc.stderr.strip()[:200]}
    if proc.returncode != 0:
        return rec
    with open(out + ".structure.json", encoding="utf-8") as fh:
        st = json.load(fh)
    titles = [s["title"] for s in st["sections"]]
    pages = [s["page"] for s in st["sections"]]
    issues = []
    if len(titles) < 3:
        issues.append(f"only {len(titles)} sections")
    if any(len(t) > 120 for t in titles):
        issues.append("title > 120 chars")
    if any(t.lower().startswith(("table", "figure", "fig.")) for t in titles):
        issues.append("table/figure caption treated as section")
    if pages != sorted(pages):
        issues.append("section pages not increasing")
    if len(titles) != len(set(titles)):
        issues.append("duplicate titles")
    rec.update({
        "page_count": st.get("page_count"),
        "mode": st.get("mode"),
        "structure_mode": st.get("structure_mode"),
        "text_mode": st.get("text_mode"),
        "section_count": len(titles),
        "warnings": st.get("warnings", []),
        "issues": issues,
        "sections": [{"page": s["page"], "level": s["level"], "title": s["title"]}
                     for s in st["sections"]],
    })
    return rec


def main() -> None:
    os.makedirs(WORK, exist_ok=True)
    pdfs = sys.argv[1:]
    if not pdfs:
        print("usage: eval_papers.py <pdf> ...", file=sys.stderr)
        sys.exit(2)
    report = [evaluate(p) for p in pdfs]
    with open(os.path.join(WORK, "..", "eval_report.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    for rec in report:
        if rec["rc"] != 0:
            print(f"\n## {rec['paper']}  FAILED rc={rec['rc']} {rec['stderr']}")
            continue
        print(f"\n## {rec['paper']}  pages={rec['page_count']} mode={rec['mode']} "
              f"sections={rec['section_count']} {rec['seconds']}s issues={rec['issues']}")
        for s in rec["sections"]:
            print(f"   p{s['page']:>3} L{s['level']}  {s['title']}")


if __name__ == "__main__":
    main()
