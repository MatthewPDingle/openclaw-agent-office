#!/usr/bin/env python3
"""Agent Office state collector.

Reads OpenClaw session data and writes agent-office/state.json for the UI.
"""

import argparse
import json
import os
import subprocess
import time
from collections import deque
from datetime import datetime, timezone
from hashlib import md5
from pathlib import Path

BASE = Path(__file__).resolve().parent
STATE_PATH = BASE / "state.json"
NAMES_PATH = BASE / "names.json"
SESSIONS_PATH = Path.home() / ".openclaw/agents/main/sessions/sessions.json"

NAME_POOL = [
    "Scout", "Beacon", "Sprocket", "Quill", "Mosaic", "Rook", "Nova",
    "Echo", "Zephyr", "Ivy", "Piper", "Kite", "Flux", "Sage", "Halo",
    "Rune", "Atlas", "Beryl", "Dock", "Marsh"
]

ZONE_POSITIONS = {
    "working": [(24, 62), (40, 64), (56, 62), (72, 64), (36, 74), (60, 74)],
    "idle": [(20, 28), (48, 26), (78, 30), (68, 74), (86, 70), (30, 72)],
    "blocked": [(12, 50), (88, 50)],
    "cron": [(10, 38), (14, 46), (18, 54)],
}


def iso_from_ms(ms):
    if not ms:
        return None
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()


def load_names():
    if NAMES_PATH.exists():
        with open(NAMES_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    names = {"agent:main:main": "Claw"}
    save_names(names)
    return names


def save_names(names):
    with open(NAMES_PATH, "w", encoding="utf-8") as f:
        json.dump(names, f, indent=2)


def assign_name(names, key):
    if key in names:
        return names[key]
    # pick first unused
    used = set(names.values())
    for n in NAME_POOL:
        if n not in used:
            names[key] = n
            save_names(names)
            return n
    # fallback
    names[key] = f"Agent-{len(names)+1}"
    save_names(names)
    return names[key]


def tail_jsonl(path, max_lines=200):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return list(deque(f, maxlen=max_lines))
    except FileNotFoundError:
        return []


def extract_tools(session_file):
    tools = []
    for line in tail_jsonl(session_file, max_lines=200):
        try:
            obj = json.loads(line)
        except Exception:
            continue
        msg = obj.get("message") or {}
        content = msg.get("content") or []
        for item in content:
            if item.get("type") == "toolCall":
                name = item.get("name")
                if name:
                    tools.append(name)
    # unique, preserve order
    seen = set()
    uniq = []
    for t in tools[::-1]:  # newest first
        if t in seen:
            continue
        seen.add(t)
        uniq.append(t)
    return list(reversed(uniq))[:6]


def load_cron_jobs():
    try:
        out = subprocess.check_output(
            ["openclaw", "cron", "list", "--json"],
            text=True,
            timeout=5,
        )
        data = json.loads(out)
        jobs = data.get("jobs", [])
        name_map = {j.get("id"): j.get("name", "Cron job") for j in jobs}
        state_map = {j.get("id"): j.get("state", {}) for j in jobs}
        return name_map, state_map
    except Exception:
        return {}, {}


def pick_position(agent_id, status, role):
    zone = "cron" if role == "cron" else status
    positions = ZONE_POSITIONS.get(zone) or ZONE_POSITIONS["idle"]
    h = int(md5(agent_id.encode("utf-8")).hexdigest(), 16)
    base = positions[h % len(positions)]
    jitter = (h % 7) - 3  # -3..3
    return {"x": base[0] + jitter, "y": base[1]}


def build_state():
    if not SESSIONS_PATH.exists():
        return {"updatedAt": datetime.now(timezone.utc).isoformat(), "agents": []}

    with open(SESSIONS_PATH, "r", encoding="utf-8") as f:
        sessions = json.load(f)

    now_ms = int(time.time() * 1000)
    names = load_names()
    cron_names, cron_states = load_cron_jobs()

    agents = []
    for key, info in sessions.items():
        role = "other"
        if key.endswith(":main"):
            role = "main"
        elif ":cron:" in key:
            role = "cron"
        elif ":subagent:" in key:
            role = "subagent"

        name = assign_name(names, key)
        updated_at = info.get("updatedAt", 0)
        age_s = max(0, (now_ms - updated_at) / 1000)

        status = "idle"
        if info.get("abortedLastRun"):
            status = "blocked"
        elif age_s < 30:
            status = "working"
        elif age_s < 120:
            status = "idle"
        else:
            status = "idle"

        task = "Idle"
        tools = []
        last_msg = iso_from_ms(updated_at)

        if role == "cron":
            job_id = key.split(":cron:")[-1]
            task = cron_names.get(job_id, "Scheduled task")
            tools = ["cron"]
            state = cron_states.get(job_id) or {}
            last_run = state.get("lastRunAtMs")
            if last_run:
                last_msg = iso_from_ms(last_run)
                if (now_ms - last_run) < 60000:
                    status = "working"
            if state.get("lastStatus") and state.get("lastStatus") != "ok":
                status = "blocked"

        if role == "main" and info.get("sessionFile"):
            task = "Chatting with Matt" if age_s < 120 else "Awaiting input"
            tools = extract_tools(info.get("sessionFile"))

        if role == "subagent":
            task = "Sub‑agent task"

        pos = pick_position(key, status, role)

        agents.append({
            "id": key,
            "name": name,
            "role": role,
            "status": status,
            "task": task,
            "tools": tools,
            "lastMessageAt": last_msg,
            "pos": pos,
        })

    return {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "agents": agents,
    }


def write_state(state):
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--watch", action="store_true", help="update every 2s")
    parser.add_argument("--interval", type=float, default=2.0)
    args = parser.parse_args()

    if args.watch:
        while True:
            write_state(build_state())
            time.sleep(args.interval)
    else:
        write_state(build_state())


if __name__ == "__main__":
    main()
