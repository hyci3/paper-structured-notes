"""Dev-only probe: validate font-size-driven heading detection on pdftohtml XML."""
import sys
import xml.etree.ElementTree as ET


def main(path: str) -> None:
    root = ET.parse(path).getroot()
    for page in root.findall("page"):
        fonts = {fs.get("id"): (float(fs.get("size")), fs.get("family", ""))
                 for fs in page.findall("fontspec")}
        lines = {}
        for t in page.findall("text"):
            txt = "".join(t.itertext())
            if not txt.strip():
                continue
            top = int(float(t.get("top")))
            key = round(top / 4) * 4
            family = fonts.get(t.get("font"), (0.0, ""))[1]
            size = fonts.get(t.get("font"), (0.0, ""))[0]
            lines.setdefault(key, []).append((int(float(t.get("left"))), txt, size, family))
        print(f"--- page {page.get('number')} ---")
        sizes_all = [p[2] for parts in lines.values() for p in parts]
        if not sizes_all:
            continue
        body = max(set(sizes_all), key=sizes_all.count)
        print(f"  body_size~{body}")
        for top in sorted(lines):
            parts = sorted(lines[top])
            text = " ".join(p[1] for p in parts).strip()
            mx = max(p[2] for p in parts)
            if mx >= body + 2 and len(text) < 120:
                print(f"  top={top:5d} size={mx:4.1f} :: {text[:110]}")


if __name__ == "__main__":
    main(sys.argv[1])
