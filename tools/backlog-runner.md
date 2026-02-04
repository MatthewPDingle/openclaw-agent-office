# Agent Office Backlog Runner

Goal: make “1h sprint” mean **1 hour** by having a durable backlog and a supervisor loop that keeps pulling tasks until the wall-clock deadline.

## Files
- `agent-office/backlog.json` — task list
- `agent-office/tools/backlog.py` — CLI to claim/complete tasks

## How to run a timed sprint (manual supervisor pattern)
This is the reliable pattern with current OpenClaw semantics:

1) Decide duration + who is running:
- duration: 60m / 120m / etc.
- who: `Claw` or `subagent-name`

2) Loop until end time:
- `./tools/backlog.py next --who Claw` → returns a task id (or `NO_TASK`)
- Work the task (make commits + screenshots)
- `./tools/backlog.py done <id>`
- Repeat

## Design notes
- We avoid relying on a single LLM turn “waiting” until the end time.
- The backlog provides a concrete “next task” source so the agent never concludes “I’m done”.
- If a task is too big, split it into 2–3 smaller tasks in `backlog.json`.

## Common commands
```bash
cd /home/therealpananon/openclaw/workspace/agent-office

# list tasks
./tools/backlog.py list
./tools/backlog.py list --status todo
./tools/backlog.py list --tag ui
./tools/backlog.py list --claimedBy Claw

# add a task
./tools/backlog.py add --id life-bar-legend \
  --title "Add legend entry for context life bar" \
  --priority 60 \
  --tags ui,agents \
  --notes "Done = legend explains full=empty; warn threshold; screenshot updated"

# edit / reprioritize
./tools/backlog.py edit life-bar-legend --priority 65 --notes "Tighten copy + include nap red"
./tools/backlog.py repri life-bar-legend --priority 70

# assign / claim next
./tools/backlog.py assign life-bar-legend --who Claw
./tools/backlog.py next --who Claw
./tools/backlog.py next --who Claw --tag ui

# done / block / unblock
./tools/backlog.py done life-bar-legend
./tools/backlog.py skip life-bar-legend --reason "needs decision"
./tools/backlog.py unblock life-bar-legend
```
