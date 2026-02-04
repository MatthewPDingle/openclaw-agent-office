#!/usr/bin/env python3
"""Simple file-based sprint backlog for Agent Office.

Backlog file: agent-office/backlog.json

Commands:
  backlog.py list [--status todo|doing|done|blocked] [--tag TAG] [--claimedBy NAME]
  backlog.py add --id ID --title TITLE [--priority N] [--tags a,b] [--notes TEXT]
  backlog.py edit <id> [--title TITLE] [--priority N] [--tags a,b] [--notes TEXT]
  backlog.py assign <id> --who NAME
  backlog.py repri <id> --priority N
  backlog.py next [--who NAME] [--tag TAG]
  backlog.py claim <id> --who NAME
  backlog.py done <id>
  backlog.py unblock <id>
  backlog.py skip <id> [--reason TEXT]

Design goals:
- Deterministic + low dependency (stdlib only)
- Safe concurrent edits via atomic write (tmp + replace)

Schema:
{
  "version": 1,
  "tasks": [
    {"id","title","priority":0-100,"status":"todo|doing|done|blocked","tags":[],"notes":"", "history":[]}
  ]
}
"""

from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
BACKLOG_PATH = BASE / "backlog.json"


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def load():
    if not BACKLOG_PATH.exists():
        return {"version": 1, "tasks": []}
    return json.loads(BACKLOG_PATH.read_text(encoding="utf-8"))


def save(data):
    tmp = BACKLOG_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, BACKLOG_PATH)


def sort_tasks(tasks):
    def key(t):
        pri = int(t.get("priority", 0) or 0)
        return (-pri, str(t.get("id", "")))
    return sorted(tasks, key=key)


def find_task(data, task_id):
    for t in data.get("tasks", []):
        if t.get("id") == task_id:
            return t
    return None


def add_hist(t, event, **extra):
    h = t.setdefault("history", [])
    entry = {"at": now_iso(), "event": event}
    entry.update(extra)
    h.append(entry)
    # cap history
    if len(h) > 200:
        del h[:-200]


def cmd_list(args):
    data = load()
    tasks = data.get("tasks", [])
    if args.status:
        tasks = [t for t in tasks if t.get("status") == args.status]
    if args.tag:
        tasks = [t for t in tasks if args.tag in (t.get("tags") or [])]
    if args.claimedBy:
        tasks = [t for t in tasks if (t.get("claimedBy") or "") == args.claimedBy]
    tasks = sort_tasks(tasks)
    for t in tasks:
        status = t.get("status", "todo")
        pri = t.get("priority", 0)
        tags = ",".join(t.get("tags", []) or [])
        who = t.get("claimedBy") or ""
        print(f"{t.get('id')}\t[{status}]\tpri={pri}\t{who}\t{t.get('title')}\t{tags}")


def cmd_next(args):
    data = load()
    tasks = [t for t in data.get("tasks", []) if t.get("status") in (None, "todo")]
    if args.tag:
        tasks = [t for t in tasks if args.tag in (t.get("tags") or [])]
    tasks = sort_tasks(tasks)
    if not tasks:
        print("NO_TASK")
        return
    t = tasks[0]
    # Claim it
    t["status"] = "doing"
    if args.who:
        t["claimedBy"] = args.who
    t["claimedAt"] = now_iso()
    add_hist(t, "claim", who=args.who or "")
    save(data)
    print(t.get("id"))


def cmd_claim(args):
    data = load()
    t = find_task(data, args.id)
    if not t:
        raise SystemExit(f"No such task: {args.id}")
    t["status"] = "doing"
    t["claimedBy"] = args.who
    t["claimedAt"] = now_iso()
    add_hist(t, "claim", who=args.who)
    save(data)


def cmd_assign(args):
    data = load()
    t = find_task(data, args.id)
    if not t:
        raise SystemExit(f"No such task: {args.id}")
    t["claimedBy"] = args.who
    add_hist(t, "assign", who=args.who)
    save(data)


def cmd_repri(args):
    data = load()
    t = find_task(data, args.id)
    if not t:
        raise SystemExit(f"No such task: {args.id}")
    t["priority"] = int(args.priority)
    add_hist(t, "reprioritize", priority=int(args.priority))
    save(data)


def cmd_add(args):
    data = load()
    if find_task(data, args.id):
        raise SystemExit(f"Task id already exists: {args.id}")
    tags = [t.strip() for t in (args.tags.split(',') if args.tags else []) if t.strip()]
    t = {
        "id": args.id,
        "title": args.title,
        "priority": int(args.priority or 0),
        "status": "todo",
        "tags": tags,
        "notes": args.notes or "",
        "history": [],
    }
    add_hist(t, "add")
    data.setdefault("tasks", []).append(t)
    save(data)


def cmd_edit(args):
    data = load()
    t = find_task(data, args.id)
    if not t:
        raise SystemExit(f"No such task: {args.id}")
    changed = {}
    if args.title is not None:
        t["title"] = args.title
        changed["title"] = True
    if args.priority is not None:
        t["priority"] = int(args.priority)
        changed["priority"] = int(args.priority)
    if args.tags is not None:
        t["tags"] = [x.strip() for x in args.tags.split(',') if x.strip()]
        changed["tags"] = True
    if args.notes is not None:
        t["notes"] = args.notes
        changed["notes"] = True
    add_hist(t, "edit", changed=list(changed.keys()))
    save(data)


def cmd_done(args):
    data = load()
    t = find_task(data, args.id)
    if not t:
        raise SystemExit(f"No such task: {args.id}")
    t["status"] = "done"
    t["doneAt"] = now_iso()
    add_hist(t, "done")
    save(data)


def cmd_unblock(args):
    data = load()
    t = find_task(data, args.id)
    if not t:
        raise SystemExit(f"No such task: {args.id}")
    t["status"] = "todo"
    add_hist(t, "unblock")
    save(data)


def cmd_skip(args):
    data = load()
    t = find_task(data, args.id)
    if not t:
        raise SystemExit(f"No such task: {args.id}")
    t["status"] = "blocked"
    add_hist(t, "blocked", reason=args.reason or "")
    save(data)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list")
    p_list.add_argument("--status", default=None)
    p_list.add_argument("--tag", default=None)
    p_list.add_argument("--claimedBy", default=None)
    p_list.set_defaults(func=cmd_list)

    p_add = sub.add_parser("add")
    p_add.add_argument("--id", required=True)
    p_add.add_argument("--title", required=True)
    p_add.add_argument("--priority", type=int, default=50)
    p_add.add_argument("--tags", default="")
    p_add.add_argument("--notes", default="")
    p_add.set_defaults(func=cmd_add)

    p_edit = sub.add_parser("edit")
    p_edit.add_argument("id")
    p_edit.add_argument("--title", default=None)
    p_edit.add_argument("--priority", type=int, default=None)
    p_edit.add_argument("--tags", default=None)
    p_edit.add_argument("--notes", default=None)
    p_edit.set_defaults(func=cmd_edit)

    p_assign = sub.add_parser("assign")
    p_assign.add_argument("id")
    p_assign.add_argument("--who", required=True)
    p_assign.set_defaults(func=cmd_assign)

    p_repri = sub.add_parser("repri")
    p_repri.add_argument("id")
    p_repri.add_argument("--priority", type=int, required=True)
    p_repri.set_defaults(func=cmd_repri)

    p_next = sub.add_parser("next")
    p_next.add_argument("--who", default=None)
    p_next.add_argument("--tag", default=None)
    p_next.set_defaults(func=cmd_next)

    p_claim = sub.add_parser("claim")
    p_claim.add_argument("id")
    p_claim.add_argument("--who", required=True)
    p_claim.set_defaults(func=cmd_claim)

    p_done = sub.add_parser("done")
    p_done.add_argument("id")
    p_done.set_defaults(func=cmd_done)

    p_unblock = sub.add_parser("unblock")
    p_unblock.add_argument("id")
    p_unblock.set_defaults(func=cmd_unblock)

    p_skip = sub.add_parser("skip")
    p_skip.add_argument("id")
    p_skip.add_argument("--reason", default=None)
    p_skip.set_defaults(func=cmd_skip)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
