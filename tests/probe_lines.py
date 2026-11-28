"""Dev-only probe: dump reconstructed lines with size/heading signals for chosen pages."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skill", "scripts"))
import extract_structure as es  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

xml, pages_arg = sys.argv[1], sys.argv[2]
want = {int(x) for x in pages_arg.split(",")}
for p in es.parse_pdf2xml(xml):
    if p["page"] not in want:
        continue
    lines = es.build_lines(p)
    pb = es.page_body_size(p)
    print(f"== page {p['page']}  page_body={pb}  lines={len(lines)}")
    for ln in lines:
        mark = "HEAD?" if es.is_heading(ln, pb, None) else "     "
        print(f"  {ln['size']:5.1f} num={ln['numeric']} b={int(ln['bold'])} {mark} :: {ln['text'][:110]}")
