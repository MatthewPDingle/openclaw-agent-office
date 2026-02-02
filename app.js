const REFRESH_MS = 2000;
const STATE_URL = 'state.json';

const layer = document.getElementById('agents-layer');
const hudStatus = document.getElementById('hud-status');
const hudRefresh = document.getElementById('hud-refresh');
const hudWorking = document.getElementById('hud-working');

const nodes = new Map();

const TOOL_ICONS = {
  web_search: '🔎',
  web_fetch: '🌐',
  exec: '🖥️',
  browser: '🧭',
  message: '💬',
  cron: '⏰',
  read: '📄',
  write: '📝',
  edit: '✏️',
  image: '🖼️',
  tts: '🔊',
  sessions_list: '🗂️',
  nodes: '📡',
  gateway: '🧰',
  file: '📁',
  git: '🌿'
};

const AVATARS = ['🤖','🧠','🧑‍💻','🛰️','🛠️','🧭','🦊','🦉','🦾','🧩','🧪','🧬'];

function hashCode(str) {
  let h = 0;
  for (let i = 0; i < str.length; i++) {
    h = (h << 5) - h + str.charCodeAt(i);
    h |= 0;
  }
  return Math.abs(h);
}

function timeAgo(ts) {
  if (!ts) return '—';
  const then = new Date(ts).getTime();
  if (!Number.isFinite(then)) return '—';
  const diff = Math.max(0, Date.now() - then);
  const s = Math.floor(diff / 1000);
  if (s < 10) return 'just now';
  if (s < 60) return `${s}s ago`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h ago`;
  const d = Math.floor(h / 24);
  return `${d}d ago`;
}

function fmtTime(ts) {
  if (!ts) return '—';
  const d = new Date(ts);
  return d.toLocaleTimeString();
}

function pickAvatar(agent) {
  if (agent.avatar) return agent.avatar;
  if (agent.role === 'main') return '🦞';
  if (agent.role === 'cron') return '⏱️';
  const idx = hashCode(agent.id || '') % AVATARS.length;
  return AVATARS[idx];
}

function toolsToIcons(tools = []) {
  const uniq = [...new Set(tools)].slice(0, 6);
  if (!uniq.length) return '🛠️';
  return uniq.map(t => TOOL_ICONS[t] || '🛠️').join(' ');
}

function truncate(str, n = 60) {
  if (!str) return '—';
  return str.length > n ? str.slice(0, n - 1) + '…' : str;
}

function createAgentNode(agent) {
  const el = document.createElement('div');
  el.className = 'agent';
  el.dataset.id = agent.id;

  const sprite = document.createElement('div');
  sprite.className = 'sprite';
  sprite.textContent = pickAvatar(agent);

  const label = document.createElement('div');
  label.className = 'label';
  const labelDot = document.createElement('span');
  labelDot.className = 'label-dot';
  const labelText = document.createElement('span');
  labelText.className = 'label-text';
  label.appendChild(labelDot);
  label.appendChild(labelText);

  const card = document.createElement('div');
  card.className = 'card';

  const name = document.createElement('div');
  name.className = 'name';

  const task = document.createElement('div');
  task.className = 'task';

  const meta = document.createElement('div');
  meta.className = 'meta';

  const state = document.createElement('span');
  state.className = 'state';

  const last = document.createElement('span');
  last.className = 'last';

  const tools = document.createElement('div');
  tools.className = 'tools';

  meta.appendChild(state);
  meta.appendChild(last);
  card.appendChild(name);
  card.appendChild(task);
  card.appendChild(meta);
  card.appendChild(tools);

  el.appendChild(sprite);
  el.appendChild(label);
  el.appendChild(card);

  el._name = name;
  el._task = task;
  el._state = state;
  el._last = last;
  el._tools = tools;
  el._labelText = labelText;
  el._labelDot = labelDot;

  el.addEventListener('click', () => {
    for (const n of nodes.values()) n.classList.remove('selected');
    el.classList.add('selected');
  });

  layer.appendChild(el);
  return el;
}

function updateAgentNode(el, agent) {
  el.dataset.status = agent.status || 'idle';
  el.style.left = `${agent.pos?.x ?? 50}%`;
  el.style.top = `${agent.pos?.y ?? 50}%`;
  el.querySelector('.sprite').textContent = pickAvatar(agent);

  el._labelText.textContent = agent.name || agent.id;
  el._labelDot.dataset.status = agent.status || 'idle';

  el._name.textContent = agent.name || agent.id;
  el._task.textContent = truncate(agent.task || 'Idle');
  el._state.textContent = (agent.status || 'idle').toUpperCase();
  el._last.textContent = `Last: ${timeAgo(agent.lastMessageAt)}`;
  el._tools.textContent = toolsToIcons(agent.tools);
}

async function fetchState() {
  const res = await fetch(`${STATE_URL}?t=${Date.now()}`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Failed to load state.json');
  return res.json();
}

function render(data) {
  const agents = data.agents || [];
  const workingCount = agents.filter(a => a.status === 'working').length;
  hudWorking.textContent = String(workingCount);
  hudRefresh.textContent = fmtTime(data.updatedAt || Date.now());

  const seen = new Set();
  for (const agent of agents) {
    seen.add(agent.id);
    let el = nodes.get(agent.id);
    if (!el) {
      el = createAgentNode(agent);
      nodes.set(agent.id, el);
    }
    updateAgentNode(el, agent);
  }

  // remove old nodes
  for (const [id, el] of nodes.entries()) {
    if (!seen.has(id)) {
      el.remove();
      nodes.delete(id);
    }
  }
}

async function tick() {
  try {
    const data = await fetchState();
    hudStatus.textContent = 'online';
    render(data);
  } catch (err) {
    hudStatus.textContent = 'offline';
    console.error(err);
  }
}

setInterval(tick, REFRESH_MS);
// initial
setTimeout(tick, 50);
