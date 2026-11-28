"""Build the shared A/B input: a 6-page slice of a real paper plus its case.json."""
from __future__ import annotations

import json
import os
import shutil

from pypdf import PdfReader, PdfWriter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tests", "fixtures", "chinchilla.pdf")
CASE_SRC = os.path.join(ROOT, "tests", ".work", "agent_trial2", "input", "case.json")
OUT = os.path.join(ROOT, "tests", ".work", "ab", "input")

os.makedirs(OUT, exist_ok=True)
reader = PdfReader(SRC)
writer = PdfWriter()
for page in reader.pages[:6]:
    writer.add_page(page)
with open(os.path.join(OUT, "paper.pdf"), "wb") as fh:
    writer.write(fh)

case = json.load(open(CASE_SRC, encoding="utf-8"))
case["case_id"] = "ab-chinchilla-p1-6"
with open(os.path.join(OUT, "case.json"), "w", encoding="utf-8", newline="\n") as fh:
    json.dump(case, fh, ensure_ascii=False, indent=2)
    fh.write("\n")

print(json.dumps({"paper": os.path.join(OUT, "paper.pdf"),
                  "bytes": os.path.getsize(os.path.join(OUT, "paper.pdf")),
                  "case": os.path.join(OUT, "case.json"),
                  "contract": list((case.get("output_contract") or {}).keys())},
                 ensure_ascii=False, indent=1))
