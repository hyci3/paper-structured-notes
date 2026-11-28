"""Dev-only helper: download a real open-access paper PDF for local probing.

Not part of the runtime Skill. Uses chunked streaming because a single
blocking read() stalls on this sandbox's proxy for larger PDFs, and retries
because arXiv occasionally stalls while generating a file on demand.
"""
import os
import sys
import time
import urllib.request


def _once(url: str, out: str, chunk: int, timeout: int, cap: int) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    total = 0
    with urllib.request.urlopen(req, timeout=timeout) as r, open(out, "wb") as f:
        while True:
            block = r.read(chunk)
            if not block:
                break
            f.write(block)
            total += len(block)
            if total > cap:
                break
    return total


def fetch(url: str, out: str, chunk: int = 32768, timeout: int = 90,
          cap: int = 40_000_000, attempts: int = 3) -> int:
    last = None
    for i in range(1, attempts + 1):
        t0 = time.time()
        try:
            total = _once(url, out, chunk, timeout, cap)
            if total < 100_000:
                raise RuntimeError(f"suspiciously small file ({total} bytes)")
            print("done", total, "elapsed", round(time.time() - t0, 1), "attempt", i)
            return total
        except Exception as exc:  # noqa: BLE001
            last = exc
            print("retry", i, type(exc).__name__, str(exc)[:80], flush=True)
            if os.path.exists(out):
                os.remove(out)
            time.sleep(3)
    raise SystemExit(f"download failed after {attempts} attempts: {last}")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        print("usage: fetch_fixture.py <url> <out.pdf> [timeout_s]", file=sys.stderr)
        sys.exit(2)
    tmo = int(sys.argv[3]) if len(sys.argv) == 4 else 90
    fetch(sys.argv[1], sys.argv[2], timeout=tmo)
