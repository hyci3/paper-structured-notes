"""Dev-only probe: inspect specific heading candidates with neighbours and margins."""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skill", "scripts"))
import extract_structure as es  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

xml, needle = sys.argv[1], sys.argv[2]
pages = es.parse_pdf2xml(xml)
for p in pages:
    lines = es.ordered_lines(p)
    pb = es.page_body_size(p)
    for i, ln in enumerate(lines):
        if needle.lower() in ln["text"].lower():
            prev = lines[i - 1] if i > 0 else None
            nxt = lines[i + 1] if i + 1 < len(lines) else None
            print(f"p{p['page']} body={pb} size={ln['size']} bold={ln['bold']} "
                  f"num={ln['numeric']} left={ln['left']:.0f}")
            print(f"   PREV size={prev['size'] if prev else None} :: {prev['text'][:70] if prev else ''}")
            print(f"   LINE :: {ln['text'][:100]}")
            print(f"   NEXT size={nxt['size'] if nxt else None} :: {nxt['text'][:70] if nxt else ''}")
            print(f"   accepted={es.is_heading(ln, pb, prev, nxt)}")
