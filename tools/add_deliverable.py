#!/usr/bin/env python3
"""Append an item to agent-office/deliverables.json.

Designed for background agents to leave short notes in the Agent Office inbox.

Usage:
  python3 tools/add_deliverable.py --title "..." --from "Claw" --summary "..." --body "..." --tags sprint,ui

Notes:
- Keeps deliverables.json as {"items": [...]}.
- De-duplicates by id if provided.
"""

import argparse
import json
import os
import uuid
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DELIVERABLES_PATH = BASE / "deliverables.json"


def now_iso_local():
    # ISO8601 with local offset (matches existing deliverables)
    return datetime.now().astimezone().isoformat(timespec="seconds")


def load_items():
    if not DELIVERABLES_PATH.exists():
        return []
    try:
        data = json.loads(DELIVERABLES_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("items"), list):
            return data["items"]
        if isinstance(data, list):
            return data
        return []
    except Exception:
        return []


def save_items(items):
    DELIVERABLES_PATH.write_text(
        json.dumps({"items": items}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--id", default=None)
    p.add_argument("--title", required=True)
    p.add_argument("--from", dest="from_", required=True)
    p.add_argument("--summary", default="")
    p.add_argument("--body", default="")
    p.add_argument("--tags", default="")
    p.add_argument("--link", default=None)
    args = p.parse_args()

    item_id = args.id or f"note-{uuid.uuid4().hex[:10]}"
    tags = [t.strip() for t in (args.tags.split(",") if args.tags else []) if t.strip()]

    item = {
        "id": item_id,
        "title": args.title,
        "from": args.from_,
        "createdAt": now_iso_local(),
        "summary": args.summary,
        "body": args.body,
    }
    if tags:
        item["tags"] = tags
    if args.link:
        item["link"] = args.link

    items = load_items()

    # Remove any existing item with same id
    items = [x for x in items if isinstance(x, dict) and x.get("id") != item_id]
    items.append(item)

    # Keep newest last (UI can decide ordering); cap to 200
    items = items[-200:]
    save_items(items)


if __name__ == "__main__":
    main()
