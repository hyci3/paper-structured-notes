"""Dev-only probe: dump raw pdf2xml elements for one page."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skill", "scripts"))
import extract_structure as es  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

xml, num = sys.argv[1], int(sys.argv[2])
for p in es.parse_pdf2xml(xml):
    if p["page"] != num:
        continue
    print("page", p["page"], "width", p["width"], "elements", len(p["elements"]))
    for e in sorted(p["elements"], key=lambda e: (e["top"], e["left"]))[:24]:
        print(f"  top={e['top']:6.1f} left={e['left']:6.1f} w={e['width']:6.1f} "
              f"size={e['size']:4.1f} :: {e['text'][:48]}")
