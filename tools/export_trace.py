"""Export a SciMaster brain.db session to a conversation-record JSONL trace.

Playground CLI accepts this format directly (one {"role","content"} object per
line, roles system/user/assistant/tool), so no further conversion is needed.

The export is faithful: assistant text and tool calls come from
assistant/message events, tool output from tool/result events. Oversized tool
output is truncated with an explicit marker.

Usage:
  python tools/export_trace.py --out trace.jsonl
  python tools/export_trace.py --session <id> --out trace.jsonl --max-tool-chars 40000
  python tools/export_trace.py --stats            # list recent sessions
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys

DEFAULT_DB = os.path.join(os.path.expanduser("~"), ".bohrium", "brain.db")


def connect(db: str) -> sqlite3.Connection:
    if not os.path.isfile(db):
        sys.exit(f"brain.db not found: {db}")
    return sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)


def blocks_text(message: dict, keep_reasoning: bool = False) -> str:
    parts = []
    for b in message.get("content") or []:
        kind = b.get("type")
        if kind == "text":
            parts.append(b.get("text", ""))
        elif kind == "tool-call":
            parts.append(f"[tool-call] {b.get('name')} {b.get('arguments', '')}")
        elif kind == "reasoning" and keep_reasoning:
            parts.append(f"[reasoning] {b.get('text', '')}")
    return "\n".join(p for p in parts if p)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--session", default=None, help="session id (default: most recently updated)")
    ap.add_argument("--out", default="trace.jsonl")
    ap.add_argument("--max-tool-chars", type=int, default=20000)
    ap.add_argument("--keep-reasoning", action="store_true")
    ap.add_argument("--stats", action="store_true", help="list recent sessions and exit")
    args = ap.parse_args()

    con = connect(args.db)
    cur = con.cursor()
    if args.stats:
        for sid, upd, ws in cur.execute(
                "select id, updated_at, workspace_path from sessions order by updated_at desc limit 10"):
            print(f"{sid}  upd={upd}  ws={ws}")
        return

    sid = args.session or cur.execute(
        "select id from sessions order by updated_at desc limit 1").fetchone()[0]
    rows = cur.execute(
        "select seq, type, data from events where session_id=? order by seq", (sid,)).fetchall()
    con.close()

    counts, truncated = {}, 0
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        for seq, etype, raw in rows:
            try:
                payload = json.loads(raw).get("data", {})
            except Exception:
                continue
            role = content = None
            if etype == "system/message":
                role, content = "system", blocks_text(payload.get("message") or {})
            elif etype == "user/message":
                role = "user"
                content = "\n".join(b.get("text", "") for b in (payload.get("content") or [])
                                    if b.get("type") == "text")
            elif etype == "assistant/message":
                role = "assistant"
                content = blocks_text(payload.get("message") or {}, args.keep_reasoning)
            elif etype == "tool/result":
                text = blocks_text(payload.get("message") or {})
                if len(text) > args.max_tool_chars:
                    text = (text[: args.max_tool_chars]
                            + f"\n…[truncated {len(text) - args.max_tool_chars} chars]")
                    truncated += 1
                role, content = "tool", text
            if not role or not content or not content.strip():
                continue
            counts[role] = counts.get(role, 0) + 1
            fh.write(json.dumps({"role": role, "content": content}, ensure_ascii=False) + "\n")

    print(json.dumps({"session": sid, "out": args.out, "bytes": os.path.getsize(args.out),
                      "lines": sum(counts.values()), "roles": counts,
                      "tool_outputs_truncated": truncated}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
