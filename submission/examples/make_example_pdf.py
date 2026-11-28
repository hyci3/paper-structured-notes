"""Generate small synthetic PDFs with KNOWN structure.

Synthetic fixtures: used only for mechanical validation of parsing, heading
detection, column ordering and anchor checking. They are not real papers and
must never be reported as such.
"""
import sys

PAGES = [
    [
        ("F2", 18, 72, 780, "Synthetic Test Paper"),
        ("F2", 14, 72, 730, "Abstract"),
        ("F1", 10, 72, 700, "This synthetic paper exists only for mechanical layout testing."),
        ("F1", 10, 72, 685, "It reports a research question, a dataset of 100 samples, and a method."),
        ("F1", 10, 72, 670, "The key finding is that accuracy improves by 3.5 percent under condition X."),
        ("F1", 10, 72, 655, "The main limitation is that only one synthetic dataset was used."),
    ],
    [
        ("F2", 14, 72, 780, "1. Introduction"),
        ("F1", 10, 72, 750, "Prior work studies synthetic layouts but ignores anchor verification."),
        ("F1", 10, 72, 735, "We ask whether a structural note can be verified against the page text."),
        ("F2", 14, 72, 700, "2. Methods"),
        ("F1", 10, 72, 670, "We generate three pages with headings in a larger bold font."),
        ("F1", 10, 72, 655, "Each page is parsed with pdftohtml and pdftotext for cross-checking."),
    ],
    [
        ("F2", 14, 72, 780, "2.1. Data"),
        ("F1", 10, 72, 750, "The dataset contains 100 synthetic samples split into 80 and 20."),
        ("F2", 14, 72, 700, "3. Results"),
        ("F1", 10, 72, 670, "Heading detection recovers every planted heading in both modes."),
        ("F1", 10, 72, 655, "Quote anchors are verified against the page text after normalization."),
    ],
]

EXPECTED_SECTIONS = ["Abstract", "1. Introduction", "2. Methods", "2.1. Data", "3. Results"]


def _esc(text: str) -> str:
    return text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def _content(lines) -> bytes:
    out = []
    for font, size, x, y, text in lines:
        out.append(f"BT /{font} {size} Tf {x} {y} Td ({_esc(text)}) Tj ET")
    return "\n".join(out).encode("latin-1")


def _write_pdf(path: str, objs: dict, content_nums, size: int) -> None:
    buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = {}
    for num in range(1, size):
        offsets[num] = len(buf)
        body = objs[num]
        if num in content_nums:
            buf += f"{num} 0 obj\n<< /Length {len(body)} >>\nstream\n".encode()
            buf += body + b"\nendstream\nendobj\n"
        else:
            buf += f"{num} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(buf)
    buf += f"xref\n0 {size}\n0000000000 65535 f \n".encode()
    for num in range(1, size):
        buf += f"{offsets[num]:010d} 00000 n \n".encode()
    buf += f"trailer\n<< /Size {size} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    with open(path, "wb") as fh:
        fh.write(buf)


def build(path: str) -> None:
    objs = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: b"<< /Type /Pages /Kids [3 0 R 5 0 R 7 0 R] /Count 3 >>",
        9: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        10: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
    }
    content_nums = [4, 6, 8]
    for pno, cno, lines in zip([3, 5, 7], content_nums, PAGES):
        objs[pno] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                     f"/Resources << /Font << /F1 9 0 R /F2 10 0 R >> >> "
                     f"/Contents {cno} 0 R >>").encode("latin-1")
        objs[cno] = _content(lines)
    _write_pdf(path, objs, content_nums, 11)


LEFT_X, RIGHT_X = 50, 320


def build_two_column(path: str) -> None:
    """One page, two columns, 25 lines each; known reading order left -> right."""
    lines = [("F2", 14, LEFT_X, 800, "1. Introduction"), ("F2", 14, RIGHT_X, 800, "2. Methods")]
    y = 770
    for i in range(1, 25):
        lines.append(("F1", 10, LEFT_X, y, f"Left column line {i:02d} alpha beta gamma"))
        lines.append(("F1", 10, RIGHT_X, y, f"Right column line {i:02d} delta epsilon zeta"))
        y -= 28
    objs = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        3: (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> /Contents 4 0 R >>"),
        4: _content(lines),
        5: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        6: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
    }
    _write_pdf(path, objs, [4], 7)


def build_blank(path: str) -> None:
    """One page with no text layer (simulates a scanned page without OCR)."""
    objs = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        3: (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"),
        4: b"",
        5: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    }
    _write_pdf(path, objs, [4], 6)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "synthetic.pdf"
    kind = sys.argv[2] if len(sys.argv) > 2 else "basic"
    {"basic": build, "two_column": build_two_column, "blank": build_blank}[kind](out)
    print("wrote", out, kind)
