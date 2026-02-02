#!/usr/bin/env python3
"""Agent Office state collector.

Reads OpenClaw session data and writes agent-office/state.json for the UI.
"""

import argparse
import json
import subprocess
import time
from collections import deque
from datetime import datetime, timezone, timedelta
from hashlib import md5
from pathlib import Path

BASE = Path(__file__).resolve().parent
STATE_PATH = BASE / "state.json"
NAMES_PATH = BASE / "names.json"
DELIVERABLES_PATH = BASE / "deliverables.json"
PLAN_PATH = BASE / "plan.json"
SESSIONS_PATH = Path.home() / ".openclaw/agents/main/sessions/sessions.json"

NAME_POOL = [
    "Scout", "Beacon", "Sprocket", "Quill", "Mosaic", "Rook", "Nova",
    "Echo", "Zephyr", "Ivy", "Piper", "Kite", "Flux", "Sage", "Halo",
    "Rune", "Atlas", "Beryl", "Dock", "Marsh"
]

ZONE_POSITIONS = {
    "working": [(28, 64), (46, 66), (64, 64), (36, 76), (56, 76), (76, 68)],
    "idle": [(24, 58), (44, 56), (66, 58), (82, 62), (32, 70), (58, 70)],
    "blocked": [(14, 60), (88, 60)],
    "cron": [(18, 78), (26, 84), (34, 88)],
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
    used = set(names.values())
    for n in NAME_POOL:
        if n not in used:
            names[key] = n
            save_names(names)
            return n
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
    seen = set()
    uniq = []
    for t in tools[::-1]:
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


def load_deliverables():
    if not DELIVERABLES_PATH.exists():
        return []
    try:
        with open(DELIVERABLES_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("items", []) if isinstance(data, dict) else data
    except Exception:
        return []


def load_plan():
    if not PLAN_PATH.exists():
        return {
            "label": "Plan: $200/mo OpenAI (local estimate)",
            "monthlyLimitUsd": 200,
            "estimatedSpendUsd": None,
        }
    try:
        with open(PLAN_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {
            "label": "Plan: $200/mo OpenAI (local estimate)",
            "monthlyLimitUsd": 200,
            "estimatedSpendUsd": None,
        }


LOCAL_TZ = datetime.now().astimezone().tzinfo
_TOKEN_CACHE = {"last_calc": 0, "daily": 0, "weekly": 0, "total": 0}


def parse_ts(ts):
    if not ts:
        return None
    try:
        if ts.endswith("Z"):
            ts = ts.replace("Z", "+00:00")
        dt = datetime.fromisoformat(ts)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(LOCAL_TZ)
    except Exception:
        return None


def compute_token_sums(sessions):
    now = datetime.now(LOCAL_TZ)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = day_start - timedelta(days=day_start.weekday())

    total = 0
    weekly = 0
    daily = 0

    for info in sessions.values():
        session_file = info.get("sessionFile")
        if not session_file:
            continue
        path = Path(session_file)
        if not path.exists():
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        obj = json.loads(line)
                    except Exception:
                        continue
                    ts = parse_ts(obj.get("timestamp") or obj.get("message", {}).get("timestamp"))
                    if not ts:
                        continue
                    usage = obj.get("message", {}).get("usage", {})
                    tokens = usage.get("totalTokens")
                    if isinstance(tokens, (int, float)) and tokens > 0:
                        tokens = int(tokens)
                    else:
                        tokens = 0
                        for key in ("input", "output", "cacheRead", "cacheWrite"):
                            if isinstance(usage.get(key), (int, float)):
                                tokens += int(usage.get(key))
                    if tokens == 0:
                        continue
                    total += tokens
                    if ts >= week_start:
                        weekly += tokens
                    if ts >= day_start:
                        daily += tokens
        except Exception:
            continue

    return daily, weekly, total


def token_sums_cached(sessions, min_interval=30):
    now = time.time()
    if now - _TOKEN_CACHE["last_calc"] < min_interval:
        return _TOKEN_CACHE["daily"], _TOKEN_CACHE["weekly"], _TOKEN_CACHE["total"]

    daily, weekly, total = compute_token_sums(sessions)
    _TOKEN_CACHE["last_calc"] = now
    _TOKEN_CACHE["daily"] = daily
    _TOKEN_CACHE["weekly"] = weekly
    _TOKEN_CACHE["total"] = total
    return daily, weekly, total


def build_stats(sessions):
    main = sessions.get("agent:main:main", {})
    context_total = main.get("contextTokens") or 0
    context_used = main.get("totalTokens") or 0
    percent = int(round((context_used / context_total) * 100)) if context_total else 0
    remaining = max(context_total - context_used, 0) if context_total else 0
    updated_at = iso_from_ms(main.get("updatedAt"))
    daily, weekly, total = token_sums_cached(sessions)

    return {
        "model": main.get("model", "—"),
        "thinkingLevel": main.get("thinkingLevel", "—"),
        "contextUsed": context_used,
        "contextTotal": context_total,
        "percentUsed": percent,
        "remainingTokens": remaining,
        "sessionTokens": main.get("totalTokens", 0),
        "tokensDaily": daily,
        "tokensWeekly": weekly,
        "tokensTotal": total,
        "updatedAt": updated_at,
    }


def assign_positions(agents):
    buckets = {"working": [], "idle": [], "blocked": [], "cron": []}
    for a in agents:
        zone = "cron" if a.get("role") == "cron" else a.get("status", "idle")
        if zone not in buckets:
            zone = "idle"
        buckets[zone].append(a)

    for zone, group in buckets.items():
        positions = ZONE_POSITIONS.get(zone) or ZONE_POSITIONS["idle"]
        group.sort(key=lambda x: x.get("id", ""))
        for idx, a in enumerate(group):
            base = positions[idx % len(positions)]
            row = idx // len(positions)
            h = int(md5(a.get("id", "").encode("utf-8")).hexdigest(), 16)
            jitter = (h % 5) - 2  # -2..2
            a["pos"] = {
                "x": base[0] + jitter + (row * 6),
                "y": base[1] + (row * 5),
            }


def build_state():
    if not SESSIONS_PATH.exists():
        return {
            "updatedAt": datetime.now(timezone.utc).isoformat(),
            "agents": [],
            "deliverables": load_deliverables(),
        }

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

        agents.append({
            "id": key,
            "name": name,
            "role": role,
            "status": status,
            "task": task,
            "tools": tools,
            "lastMessageAt": last_msg,
        })

    assign_positions(agents)

    return {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "agents": agents,
        "deliverables": load_deliverables(),
        "stats": build_stats(sessions),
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
