"""Dev-only probe: list candidate heading lines with size/margin context for a page."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skill", "scripts"))
import extract_structure as es  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

xml = sys.argv[1]
pages_wanted = {int(x) for x in sys.argv[2].split(",")} if len(sys.argv) > 2 else None
min_ratio = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0

for p in es.parse_pdf2xml(xml):
    if pages_wanted and p["page"] not in pages_wanted:
        continue
    lines = es.ordered_lines(p)
    body = es.page_body_size(p)
    margins = es.page_margins(lines, body, p.get("width") or 0.0)
    print(f"\n== page {p['page']} body={body} width={p.get('width')} margins={[round(m) for m in margins]} "
          f"multicol={es.page_is_multicolumn(p)}")
    for i, ln in enumerate(lines):
        if ln["size"] < body + min_ratio:
            continue
        prev = lines[i - 1] if i > 0 else None
        nxt = lines[i + 1] if i + 1 < len(lines) else None
        ok = es.is_heading(ln, body, prev, nxt, margins, p.get("width") or 0.0)
        print(f"  {'HIT ' if ok else '    '} size={ln['size']:<5} bold={int(ln['bold'])} "
              f"left={ln['left']:<5.0f} :: {ln['text'][:80]}")
