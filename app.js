const REFRESH_MS = 2000;
const STATE_URL = 'state.json';

const layer = document.getElementById('agents-layer');
const hudStatus = document.getElementById('hud-status');
const hudRefresh = document.getElementById('hud-refresh');
const hudWorking = document.getElementById('hud-working');
const hudInbox = document.getElementById('hud-inbox');
const inboxList = document.getElementById('inbox-list');
const inboxPanel = document.getElementById('inbox-panel');
const inboxDesk = document.getElementById('inbox-desk');
const inboxClose = document.getElementById('inbox-close');

const modal = document.getElementById('jrpg-modal');
const modalTitle = document.getElementById('jrpg-title');
const modalFrom = document.getElementById('jrpg-from');
const modalText = document.getElementById('jrpg-text');
const modalClose = document.getElementById('jrpg-close');
const modalLink = document.getElementById('jrpg-link');

const buildSign = document.getElementById('build-sign');

const wbModel = document.getElementById('wb-model');
const wbThinking = document.getElementById('wb-thinking');
const wbContext = document.getElementById('wb-context');
const wbRemaining = document.getElementById('wb-remaining');
const wbTokens = document.getElementById('wb-tokens');
const wbToday = document.getElementById('wb-today');
const wbWeek = document.getElementById('wb-week');
const wbTotal = document.getElementById('wb-total');
const wbUpdated = document.getElementById('wb-updated');
const wbChannels = document.getElementById('wb-channels');
const wbRestart = document.getElementById('wb-restart');
const wbBar = document.getElementById('wb-bar');
const wbCompaction = document.getElementById('wb-compaction');
const wbCompactionIcon = document.getElementById('wb-compaction-icon');
const wbCompactionText = document.getElementById('wb-compaction-text');

const nodes = new Map();
let typeTimer = null;

const TOOL_ICONS = {
  web_search: 'WS',
  web_fetch: 'WF',
  exec: 'EX',
  browser: 'BR',
  message: 'MSG',
  cron: 'CRN',
  read: 'RD',
  write: 'WR',
  edit: 'ED',
  image: 'IMG',
  tts: 'TTS',
  sessions_list: 'SESS',
  nodes: 'NODE',
  gateway: 'GTWY',
  file: 'FILE',
  git: 'GIT'
};

const AVATARS = ['🤖','🧠','🧑‍💻','🛰️','🛠️','🧭','🦊','🦉','🦾','🧩','🧪','🧬'];
const PALETTES = [
  ['#e6e6e6', '#8ed1fc', '#0693e3', '#0b2e59'],
  ['#f7d794', '#f3a683', '#f19066', '#574b90'],
  ['#c7ecee', '#7ed6df', '#22a6b3', '#130f40'],
  ['#f8a5c2', '#f78fb3', '#cf6a87', '#574b90'],
  ['#badc58', '#6ab04c', '#1e7f5c', '#0a3d62'],
];

function mulberry32(a) {
  return function() {
    let t = a += 0x6D2B79F5;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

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
  if (!uniq.length) return '—';
  return uniq.map(t => TOOL_ICONS[t] || String(t).slice(0, 4).toUpperCase()).join(' ');
}

function truncate(str, n = 60) {
  if (!str) return '—';
  return str.length > n ? str.slice(0, n - 1) + '…' : str;
}

function renderPixelAvatar(canvas, seed, role) {
  const ctx = canvas.getContext('2d');
  const rand = mulberry32(seed);
  const palette = PALETTES[seed % PALETTES.length];
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = '#0b1020';
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  for (let y = 0; y < 8; y++) {
    for (let x = 0; x < 4; x++) {
      if (rand() > 0.5) {
        const color = palette[Math.floor(rand() * palette.length)];
        ctx.fillStyle = color;
        ctx.fillRect(x * 2, y * 2, 2, 2);
        ctx.fillRect((7 - x) * 2, y * 2, 2, 2);
      }
    }
  }

  // eyes + mouth for character feel
  ctx.fillStyle = '#111827';
  ctx.fillRect(6, 6, 2, 2);
  ctx.fillRect(8, 6, 2, 2);
  ctx.fillStyle = '#1f2937';
  ctx.fillRect(7, 9, 2, 1);

  if (role === 'main') {
    ctx.fillStyle = '#ff6b4a';
    ctx.fillRect(6, 0, 4, 2);
  }
}

function createAgentNode(agent) {
  const el = document.createElement('div');
  el.className = 'agent';
  el.dataset.id = agent.id;

  const sprite = document.createElement('div');
  sprite.className = 'sprite';

  const canvas = document.createElement('canvas');
  canvas.className = 'pixel-avatar';
  canvas.width = 16;
  canvas.height = 16;
  sprite.appendChild(canvas);

  const badge = document.createElement('div');
  badge.className = 'badge';
  badge.textContent = agent.role === 'cron' ? 'CRN' : (agent.role === 'main' ? 'MAIN' : 'SUB');
  sprite.appendChild(badge);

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
  el._canvas = canvas;
  el._badge = badge;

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

  el._labelText.textContent = agent.name || agent.id;
  el._labelDot.dataset.status = agent.status || 'idle';

  el._name.textContent = agent.name || agent.id;
  el._task.textContent = truncate(agent.task || 'Idle');
  el._state.textContent = (agent.status || 'idle').toUpperCase();
  el._last.textContent = `Last: ${timeAgo(agent.lastMessageAt)}`;
  el._tools.textContent = toolsToIcons(agent.tools);

  const seed = hashCode(agent.id || '');
  renderPixelAvatar(el._canvas, seed, agent.role);
  el._badge.textContent = agent.role === 'cron' ? 'CRN' : (agent.role === 'main' ? 'MAIN' : 'SUB');
}

async function fetchState() {
  const res = await fetch(`${STATE_URL}?t=${Date.now()}`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Failed to load state.json');
  return res.json();
}

const DISMISSED_KEY = 'agentOffice.dismissedDeliverableIds';

function loadDismissed() {
  try {
    const raw = localStorage.getItem(DISMISSED_KEY);
    const arr = raw ? JSON.parse(raw) : [];
    return new Set(Array.isArray(arr) ? arr : []);
  } catch {
    return new Set();
  }
}

function saveDismissed(set) {
  try {
    localStorage.setItem(DISMISSED_KEY, JSON.stringify([...set].slice(-500)));
  } catch {
    // ignore
  }
}

function dismissDeliverable(id) {
  if (!id) return;
  const d = loadDismissed();
  d.add(id);
  saveDismissed(d);
}

function renderInbox(items = []) {
  const dismissed = loadDismissed();
  const visible = (items || []).filter(it => !dismissed.has(it.id));

  inboxList.innerHTML = '';
  hudInbox.textContent = String(visible.length);

  visible.forEach((item, idx) => {
    const el = document.createElement('div');
    el.className = 'inbox-item';
    el.dataset.idx = String(idx);

    const title = document.createElement('div');
    title.className = 'title';
    title.textContent = item.title || 'Untitled';

    const from = document.createElement('div');
    from.className = 'from';
    from.textContent = `From: ${item.from || 'Unknown'}`;

    const time = document.createElement('div');
    time.className = 'time';
    time.textContent = item.createdAt ? new Date(item.createdAt).toLocaleString() : '—';

    const dismissBtn = document.createElement('button');
    dismissBtn.className = 'inbox-dismiss';
    dismissBtn.type = 'button';
    dismissBtn.textContent = 'DISMISS';
    dismissBtn.title = 'Dismiss this note';
    dismissBtn.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      dismissDeliverable(item.id);
      renderInbox(items);
    });

    el.appendChild(title);
    el.appendChild(from);
    el.appendChild(time);
    el.appendChild(dismissBtn);

    el.addEventListener('click', () => openDialog(item));
    inboxList.appendChild(el);
  });
}

function typeText(text) {
  if (typeTimer) clearInterval(typeTimer);
  modalText.textContent = '';
  let i = 0;
  typeTimer = setInterval(() => {
    modalText.textContent += text[i] || '';
    i += 1;
    if (i >= text.length) {
      clearInterval(typeTimer);
      typeTimer = null;
    }
  }, 12);
}

function openDialog(item) {
  modal.classList.remove('hidden');
  modalTitle.textContent = item.title || 'Brief';
  modalFrom.textContent = `From: ${item.from || 'Unknown'} · ${item.createdAt ? new Date(item.createdAt).toLocaleString() : ''}`;
  const body = item.body || item.summary || '—';
  typeText(body);

  if (item.link) {
    modalLink.classList.remove('hidden');
    modalLink.onclick = () => window.open(item.link, '_blank');
  } else {
    modalLink.classList.add('hidden');
  }
}

function closeDialog() {
  modal.classList.add('hidden');
  if (typeTimer) clearInterval(typeTimer);
}

modalClose.addEventListener('click', closeDialog);
modal.addEventListener('click', (e) => {
  if (e.target.classList.contains('jrpg-overlay')) closeDialog();
});

function openInbox() {
  inboxPanel.classList.remove('hidden');
}
function closeInbox() {
  inboxPanel.classList.add('hidden');
}

if (inboxDesk) inboxDesk.addEventListener('click', openInbox);
if (inboxClose) inboxClose.addEventListener('click', closeInbox);

// keyboard shortcut: I to toggle inbox
window.addEventListener('keydown', (e) => {
  if (e.key.toLowerCase() === 'i') {
    if (inboxPanel.classList.contains('hidden')) openInbox();
    else closeInbox();
  }
});

function updateWhiteboard(stats = {}) {
  const model = stats.model || '—';
  const used = stats.contextUsed || 0;
  const total = stats.contextTotal || 0;
  const percent = stats.percentUsed || (total ? Math.round((used / total) * 100) : 0);
  const remaining = stats.remainingTokens ?? (total ? total - used : 0);
  const tokens = stats.sessionTokens ?? used;

  wbModel.textContent = model;
  if (wbThinking) wbThinking.textContent = stats.thinkingLevel || '—';
  wbContext.textContent = total ? `${used.toLocaleString()} / ${total.toLocaleString()} (${percent}%)` : '—';
  wbRemaining.textContent = total ? remaining.toLocaleString() : '—';
  wbTokens.textContent = tokens ? tokens.toLocaleString() : '—';
  if (wbToday) wbToday.textContent = (stats.tokensDaily === null || stats.tokensDaily === undefined)
    ? '—'
    : stats.tokensDaily.toLocaleString();
  if (wbWeek) wbWeek.textContent = (stats.tokensWeekly === null || stats.tokensWeekly === undefined)
    ? '—'
    : stats.tokensWeekly.toLocaleString();
  if (wbTotal) wbTotal.textContent = (stats.tokensTotal === null || stats.tokensTotal === undefined)
    ? '—'
    : stats.tokensTotal.toLocaleString();
  wbUpdated.textContent = stats.updatedAt ? new Date(stats.updatedAt).toLocaleTimeString() : '—';
  wbBar.style.width = `${Math.min(100, Math.max(0, percent))}%`;

  // Compaction risk indicator (heuristic): we don't get an explicit "compaction" signal,
  // so we approximate based on context utilization.
  //
  // Thresholds:
  // - <60%: OK
  // - 60-79%: WATCH
  // - 80-89%: WARNING (likely nearing compaction)
  // - >=90%: DANGER (compaction very likely / imminent)
  const level = percent >= 90 ? 'danger'
    : percent >= 80 ? 'warning'
    : percent >= 60 ? 'watch'
    : 'ok';

  if (wbCompaction) wbCompaction.dataset.level = level;
  // Icon is rendered via CSS (pixel dot); keep DOM text empty for consistency.
  if (wbCompactionIcon) wbCompactionIcon.textContent = '';

  if (wbCompactionText) wbCompactionText.textContent =
    level === 'danger' ? 'COMPACTING'
    : level === 'warning' ? 'SOON'
    : level === 'watch' ? 'WATCH'
    : 'OK';

  // Bar color follows the same levels
  wbBar.dataset.level = level;
}

let currentBuildId = null;

function channelToIcon(c = {}) {
  const name = (c.name || '').toLowerCase();
  const base = name.includes('whatsapp') ? '🟢WA'
    : name.includes('signal') ? '🟣SIG'
    : name.includes('telegram') ? '🔵TG'
    : name.includes('discord') ? '🟦DC'
    : name.includes('slack') ? '🟩SL'
    : name.includes('google') ? '🟨GC'
    : '▫️CH';

  const enabled = c.enabled !== false;
  const state = String(c.state || '').toUpperCase();

  if (!enabled) return `🚫${base}`;
  if (state.includes('OK') || state.includes('LINKED') || state.includes('ON')) return `✅${base}`;
  if (state.includes('WARN') || state.includes('ERROR') || state.includes('FAIL')) return `⚠️${base}`;
  return `…${base}`;
}

function render(data) {
  // auto-reload when UI files changed on disk
  const buildId = data?.ui?.buildId;
  if (buildId) {
    if (!currentBuildId) currentBuildId = buildId;
    else if (currentBuildId !== buildId) {
      console.log('UI build changed; reloading…', { from: currentBuildId, to: buildId });
      location.reload();
      return;
    }
  }

  // show human-readable version on wall sign
  if (buildSign) {
    const version = data?.ui?.version;
    buildSign.textContent = version ? version : (buildId ? `build ${buildId}` : 'AO-DEV');
    buildSign.title = version
      ? `Agent Office ${version}`
      : (buildId ? `Agent Office build ${buildId}` : 'Agent Office build');
  }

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

  for (const [id, el] of nodes.entries()) {
    if (!seen.has(id)) {
      el.remove();
      nodes.delete(id);
    }
  }

  renderInbox(data.deliverables || []);
  updateWhiteboard(data.stats || {});

  // Channels strip
  if (wbChannels) {
    const chans = Array.isArray(data.channels) ? data.channels : [];
    wbChannels.textContent = chans.length ? chans.map(channelToIcon).join(' ') : '—';
    wbChannels.title = chans.map(c => `${c.name || 'Channel'}: ${c.state || '—'}${c.detail ? ' — ' + c.detail : ''}`).join('\n');
  }

  // Restart sentinel
  if (wbRestart) {
    const r = data.restart;
    if (r && r.ts) {
      const dt = new Date(r.ts);
      const msg = r.message ? truncate(r.message, 40) : '—';
      wbRestart.textContent = `${dt.toLocaleTimeString()} · ${String(r.status || '').toUpperCase() || '—'} · ${msg}`;
      wbRestart.title = JSON.stringify(r, null, 2);
    } else {
      wbRestart.textContent = '—';
      wbRestart.title = '';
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
setTimeout(tick, 50);
