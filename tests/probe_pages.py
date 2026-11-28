"""Dev-only probe: per-page multi-column flag and page-text head."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skill", "scripts"))
import extract_structure as es  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

xml, pages_jsonl = sys.argv[1], sys.argv[2]
pages = {p["page"]: p for p in es.parse_pdf2xml(xml)}
texts = {}
with open(pages_jsonl, encoding="utf-8") as fh:
    for line in fh:
        rec = json.loads(line)
        texts[rec["page"]] = rec["text"]

for num in sorted(pages):
    stats = {}
    es.build_lines(pages[num], stats)
    head = texts.get(num, "").replace("\n", " ")[:90]
    print(f"p{num:02d} multi={int(bool(stats.get('is_multi')))} "
          f"splits={stats.get('split_bands')} :: {head}")
