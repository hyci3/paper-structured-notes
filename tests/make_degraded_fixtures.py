"""Build two degraded-input fixtures for the extraction tests.

1. scanned.pdf   -- page 1 of a real paper rendered to an image and wrapped in a
                    PDF, i.e. no text layer (stands in for a scanned document).
2. encrypted.pdf -- the three-page synthetic fixture, AES-encrypted with a user
                    password, i.e. readable only after decryption.

Usage: python tests/make_degraded_fixtures.py [source.pdf]
"""
from __future__ import annotations

import os
import subprocess
import sys

from PIL import Image
from pypdf import PdfReader, PdfWriter

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "fixtures")
sys.path.insert(0, HERE)
import make_synthetic_pdf as syn  # noqa: E402


def build_scanned(source: str, out: str) -> None:
    png_prefix = os.path.join(FIX, "_scan_page")
    subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "1", "-l", "1",
                    source, png_prefix], check=True, capture_output=True)
    png = png_prefix + "-01.png"
    if not os.path.isfile(png):
        png = png_prefix + "-1.png"
    img = Image.open(png).convert("RGB")
    img.save(out, "PDF", resolution=110.0)
    os.remove(png)


def build_encrypted(out: str) -> None:
    tmp = os.path.join(FIX, "_syn_plain.pdf")
    syn.build(tmp)
    reader = PdfReader(tmp)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    writer.encrypt(user_password="secret", owner_password="owner-secret", algorithm="RC4-128")
    with open(out, "wb") as fh:
        writer.write(fh)
    os.remove(tmp)


def main() -> None:
    os.makedirs(FIX, exist_ok=True)
    source = sys.argv[1] if len(sys.argv) > 1 else os.path.join(FIX, "chinchilla.pdf")
    scanned = os.path.join(FIX, "scanned.pdf")
    encrypted = os.path.join(FIX, "encrypted.pdf")
    if os.path.isfile(source):
        build_scanned(source, scanned)
        print("scanned:", scanned, os.path.getsize(scanned), "bytes")
    else:
        print("skip scanned (no source PDF):", source)
    build_encrypted(encrypted)
    print("encrypted:", encrypted, os.path.getsize(encrypted), "bytes")


if __name__ == "__main__":
    main()
