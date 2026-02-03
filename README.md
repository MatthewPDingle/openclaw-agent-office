# Agent Office (fun status UI)

A lightweight local dashboard that renders an “office” with a character per agent/sub‑agent.
Refreshes every **2 seconds** and animates movement smoothly.

## Quick start

1) **Start the state collector** (updates `state.json` every 2s):
```bash
cd /home/therealpananon/openclaw/workspace/agent-office
python3 collector.py --watch
```

2) **Serve the UI** (simple static server):
```bash
cd /home/therealpananon/openclaw/workspace/agent-office
python3 -m http.server 8787
```

3) Open in browser:
```
http://localhost:8787
```

## What it shows
- **Name** (from `names.json`)
- **Task** (best‑effort, derived from session type)
- **State**: idle / working / blocked
- **Tool icons/tags** (from recent tool calls where available)
- **Last message timestamp**
- **Inbox** (deliverables from `deliverables.json`)
- **Whiteboard** (context window + token usage)

### Leaving notes in the inbox (for background agents)
Append an item to the inbox:
```bash
cd /home/therealpananon/openclaw/workspace/agent-office
python3 tools/add_deliverable.py \
  --title "FFVI UI sprint" \
  --from "Claw" \
  --summary "What changed" \
  --body "Details…" \
  --tags sprint,ui
```

**UI interaction:** hover to see the full detail card, click to pin it open. Click inbox items to open a JRPG‑style dialog.

## Rename agents
Edit `names.json`:
```json
{
  "agent:main:main": "Claw",
  "agent:main:subagent:abcd...": "Scout"
}
```

## Notes
- Cron jobs are labeled using `openclaw cron list --json`.
- Sub‑agents don’t always have transcripts; their task is a placeholder by default.
- If you want more detailed “task” strings, we can add a lightweight task log later.
