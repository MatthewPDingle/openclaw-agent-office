#!/usr/bin/env python3
"""Agent Office sprint supervisor (5-minute tick style).

Purpose
- Make sprints durable across agent runs by persisting a sprint state file and
  providing a deterministic "tick" that can be invoked repeatedly (manually,
  via cron, or by an outer supervisor).

This script does NOT magically do the work; it manages:
- sprint wall-clock window (start/end)
- backlog task claiming each tick

Files
- agent-office/sprint-state.json
- agent-office/backlog.json (via tools/backlog.py)

Commands
  sprint.py start --minutes 60 --tick 5 --who Claw [--tag ui]
  sprint.py tick
  sprint.py status
  sprint.py stop

Typical use (manual)
  cd agent-office
  ./tools/sprint.py start --minutes 60 --tick 5 --who Claw --tag ui
  # every ~5 minutes:
  ./tools/sprint.py tick

Exit codes
- 0: success
- 2: no active sprint (tick/status)
- 3: sprint finished
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
STATE_PATH = BASE / "sprint-state.json"
BACKLOG_TOOL = str((BASE / "tools" / "backlog.py").resolve())


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def load_state():
    if not STATE_PATH.exists():
        return None
    return json.loads(STATE_PATH.read_text(encoding="utf-8"))


def save_state(st):
    tmp = STATE_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(st, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, STATE_PATH)


def is_active(st):
    if not st:
        return False
    end = st.get("endAtMs") or 0
    return int(time.time() * 1000) < int(end)


def backlog_next(who: str | None, tag: str | None):
    cmd = [sys.executable, BACKLOG_TOOL, "next"]
    if who:
        cmd += ["--who", who]
    if tag:
        cmd += ["--tag", tag]
    out = subprocess.check_output(cmd, text=True).strip()
    return out


def cmd_start(args):
    start_ms = int(time.time() * 1000)
    end_ms = start_ms + int(args.minutes * 60 * 1000)
    st = {
        "version": 1,
        "startedAt": now_iso(),
        "startedAtMs": start_ms,
        "endAt": datetime.fromtimestamp(end_ms / 1000).astimezone().isoformat(timespec="seconds"),
        "endAtMs": end_ms,
        "tickMinutes": args.tick,
        "who": args.who,
        "tag": args.tag,
        "ticks": [],
    }
    save_state(st)
    print(f"SPRINT_STARTED endAt={st['endAt']} tick={args.tick}m who={args.who} tag={args.tag or '-'}")


def cmd_status(_args):
    st = load_state()
    if not st:
        print("NO_SPRINT")
        raise SystemExit(2)
    now_ms = int(time.time() * 1000)
    end_ms = int(st.get("endAtMs") or 0)
    remaining_s = max(0, (end_ms - now_ms) // 1000)
    print(json.dumps({
        "active": is_active(st),
        "endAt": st.get("endAt"),
        "tickMinutes": st.get("tickMinutes"),
        "who": st.get("who"),
        "tag": st.get("tag"),
        "remainingSeconds": remaining_s,
        "ticks": len(st.get("ticks") or []),
    }, indent=2))


def cmd_tick(_args):
    st = load_state()
    if not st:
        print("NO_SPRINT")
        raise SystemExit(2)

    if not is_active(st):
        print("SPRINT_FINISHED")
        raise SystemExit(3)

    who = st.get("who")
    tag = st.get("tag")
    tick_id = len(st.get("ticks") or []) + 1

    task_id = backlog_next(who=who, tag=tag)

    entry = {
        "at": now_iso(),
        "atMs": int(time.time() * 1000),
        "tick": tick_id,
        "taskId": task_id,
    }
    st.setdefault("ticks", []).append(entry)
    save_state(st)

    print(json.dumps({
        "tick": tick_id,
        "taskId": task_id,
        "endAt": st.get("endAt"),
        "who": who,
        "tag": tag,
    }))


def cmd_stop(_args):
    st = load_state()
    if not st:
        print("NO_SPRINT")
        raise SystemExit(2)
    st["stoppedAt"] = now_iso()
    st["endAtMs"] = int(time.time() * 1000)
    st["endAt"] = datetime.fromtimestamp(st["endAtMs"] / 1000).astimezone().isoformat(timespec="seconds")
    save_state(st)
    print("SPRINT_STOPPED")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_start = sub.add_parser("start")
    p_start.add_argument("--minutes", type=int, default=60)
    p_start.add_argument("--tick", type=int, default=5)
    p_start.add_argument("--who", default="Claw")
    p_start.add_argument("--tag", default=None)
    p_start.set_defaults(func=cmd_start)

    p_status = sub.add_parser("status")
    p_status.set_defaults(func=cmd_status)

    p_tick = sub.add_parser("tick")
    p_tick.set_defaults(func=cmd_tick)

    p_stop = sub.add_parser("stop")
    p_stop.set_defaults(func=cmd_stop)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
