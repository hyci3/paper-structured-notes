"""Dev-only helper: download a real open-access paper PDF for local probing.

Not part of the runtime Skill. Uses chunked streaming because a single
blocking read() stalls on this sandbox's proxy for larger PDFs.
"""
import sys
import time
import urllib.request


def fetch(url: str, out: str, chunk: int = 32768, timeout: int = 20,
          cap: int = 30_000_000) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    t0 = time.time()
    total = 0
    with urllib.request.urlopen(req, timeout=timeout) as r, open(out, "wb") as f:
        while True:
            block = r.read(chunk)
            if not block:
                break
            f.write(block)
            total += len(block)
            if total % (chunk * 10) == 0:
                print("progress", total, round(time.time() - t0, 1), flush=True)
            if total > cap:
                print("cap exceeded", total)
                return total
    print("done", total, "elapsed", round(time.time() - t0, 1))
    return total


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("usage: fetch_fixture.py <url> <out.pdf>", file=sys.stderr)
        sys.exit(2)
    fetch(sys.argv[1], sys.argv[2])
