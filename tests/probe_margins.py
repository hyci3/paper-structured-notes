"""Dev-only probe: per-page margin clusters and column boundary."""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skill", "scripts"))
import extract_structure as es  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

xml = sys.argv[1]
want = {int(x) for x in sys.argv[2].split(",")} if len(sys.argv) > 2 else None
for p in es.parse_pdf2xml(xml):
    if want and p["page"] not in want:
        continue
    lines = es.build_lines(p)
    sizes = sorted(l["size"] for l in lines if l["size"] > 0)
    med = sizes[len(sizes) // 2] if sizes else 0
    cand = [round(l["left"]) for l in lines
            if len(l["text"]) >= 30 and l["size"] <= med * 1.25
            and es.numeric_token_count(l["text"]) <= 1
            and len([w for w in l["text"].split() if len(w) >= 2]) >= 3]
    cnt = Counter(cand)
    print(f"p{p['page']:02d} width={p['width']:.0f} med={med:.0f} cand={len(cand)} "
          f"lefts={sorted(cnt.items(), key=lambda x:-x[1])[:6]} boundary={es.column_boundary(p):.1f}")
