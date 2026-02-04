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
const inboxClear = document.getElementById('inbox-clear');

const backlogCabinet = document.getElementById('backlog-cabinet');
const backlogPanel = document.getElementById('backlog-panel');
const backlogList = document.getElementById('backlog-list');
const backlogMeta = document.getElementById('backlog-meta');
const backlogClose = document.getElementById('backlog-close');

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
const wbSpend = document.getElementById('wb-spend');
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
  // Modern JP office-ish: cool neutrals + restrained accent
  ['#e7e2d4', '#d8d2c3', '#1c263c', '#50a0dc'],
  ['#e7e2d4', '#c6bfb0', '#0f1423', '#4cbaa3'],
  ['#d8d2c3', '#c6bfb0', '#1c263c', '#d6b15a'],
  ['#e7e2d4', '#c6bfb0', '#0f1423', '#b48a46'],
  ['#d8d2c3', '#9b9080', '#1c263c', '#50a0dc'],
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

const CAST = [
  'terra','locke','celes','edgar','sabin','cyan','shadow','setzer','relm','strago',
  // originals once we run out of cast / want extras
  'kappa','oni'
];

const avatarCache = new Map();

function pickCastKey(agent) {
  // Sprint phase 1: force a single "gold standard" character while we iterate until PASS.
  // Once Locke passes, re-enable CAST mapping and roll out to the rest.
  return 'locke';
}

function getAvatarImage(key) {
  if (avatarCache.has(key)) return avatarCache.get(key);
  const img = new Image();
  img.src = `assets/avatars/${key}.png`;
  avatarCache.set(key, img);
  return img;
}

function renderPixelAvatar(canvas, seed, role, agent) {
  const ctx = canvas.getContext('2d');
  const key = pickCastKey(agent || { id: String(seed), role });
  const img = getAvatarImage(key);

  const W = canvas.width;
  const H = canvas.height;

  ctx.clearRect(0, 0, W, H);
  ctx.imageSmoothingEnabled = false;

  // Draw when available; fall back to simple block while loading.
  if (img.complete && img.naturalWidth) {
    ctx.drawImage(img, 0, 0, W, H);
  } else {
    ctx.fillStyle = '#0f1423';
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = role === 'cron' ? '#d6b15a' : (role === 'main' ? '#ff6b4a' : '#4cbaa3');
    ctx.fillRect(2, 2, W - 4, H - 4);
  }
}

function createAgentNode(agent) {
  const el = document.createElement('div');
  el.className = 'agent';
  el.dataset.id = agent.id;

  const sprite = document.createElement('div');
  sprite.className = 'sprite';

  const life = document.createElement('div');
  life.className = 'life';
  const lifeFill = document.createElement('div');
  lifeFill.className = 'life-fill';
  life.appendChild(lifeFill);
  sprite.appendChild(life);

  const canvas = document.createElement('canvas');
  canvas.className = 'pixel-avatar';
  // Higher-res sprite head+body for readability.
  canvas.width = 16;
  canvas.height = 24;
  sprite.appendChild(canvas);

  const zzz = document.createElement('div');
  zzz.className = 'zzz';
  zzz.textContent = 'Zzz';
  sprite.appendChild(zzz);

  const badge = document.createElement('div');
  badge.className = 'badge';
  badge.textContent = agent.role === 'cron' ? 'CRN' : (agent.role === 'main' ? 'MAIN' : 'SUB');
  sprite.appendChild(badge);

  const napTag = document.createElement('div');
  napTag.className = 'nap-tag';
  napTag.textContent = 'NAP';
  napTag.style.display = 'none';
  sprite.appendChild(napTag);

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
  el._zzz = zzz;
  el._badge = badge;
  el._napTag = napTag;
  el._lifeFill = lifeFill;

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
  renderPixelAvatar(el._canvas, seed, agent.role, agent);
  // Context window life bar
  // Life bar is FULL when context is EMPTY; drains as context is used.
  const used = Math.max(0, Math.min(100, agent.compaction?.percentUsed ?? 0));
  const pct = 100 - used;
  el._lifeFill.style.width = `${pct}%`;
  // Warn when life is low (context nearly full)
  const needsNap = !!agent.compaction?.needsCompaction;
  el._lifeFill.dataset.state = (needsNap ? 'nap' : (pct <= 15 ? 'warn' : 'ok'));
  el.dataset.nap = needsNap ? 'true' : 'false';
  if (el._zzz) el._zzz.style.display = needsNap ? 'block' : 'none';
  if (el._napTag) el._napTag.style.display = needsNap ? 'grid' : 'none';

  const total = agent.compaction?.contextTotal ?? 0;
  const rem = agent.compaction?.remainingTokens ?? 0;
  const lifeTitle = total
    ? `Context life: ${pct}% · used ${used}% · remaining ${rem.toLocaleString()} tokens`
    : `Context life: ${pct}%`;
  el._lifeFill.title = lifeTitle;
  // Also attach to sprite for easier hover targeting.
  if (el._canvas) el._canvas.title = lifeTitle;

  el._badge.textContent = agent.role === 'cron' ? 'CRN' : (agent.role === 'main' ? 'MAIN' : 'SUB');
}

async function fetchState() {
  const res = await fetch(`${STATE_URL}?t=${Date.now()}`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Failed to load state.json');
  return res.json();
}

const DISMISSED_KEY = 'agentOffice.dismissedDeliverableIds';
const READ_KEY = 'agentOffice.readDeliverableIds';

function loadDismissed() {
  try {
    const raw = localStorage.getItem(DISMISSED_KEY);
    const arr = raw ? JSON.parse(raw) : [];
    return new Set(Array.isArray(arr) ? arr : []);
  } catch {
    return new Set();
  }
}

function loadRead() {
  try {
    const raw = localStorage.getItem(READ_KEY);
    const arr = raw ? JSON.parse(raw) : [];
    return new Set(Array.isArray(arr) ? arr : []);
  } catch {
    return new Set();
  }
}

function saveRead(set) {
  try {
    localStorage.setItem(READ_KEY, JSON.stringify([...set].slice(-1000)));
  } catch {
    // ignore
  }
}

function markRead(id) {
  if (!id) return;
  const r = loadRead();
  if (r.has(id)) return;
  r.add(id);
  saveRead(r);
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
  const read = loadRead();
  const visible = (items || []).filter(it => !dismissed.has(it.id));
  const unreadCount = visible.filter(it => !read.has(it.id)).length;

  inboxList.innerHTML = '';
  hudInbox.textContent = String(unreadCount);

  visible.forEach((item, idx) => {
    const el = document.createElement('div');
    el.className = 'inbox-item';
    if (!read.has(item.id)) el.classList.add('unread');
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

    el.addEventListener('click', () => {
      markRead(item.id);
      openDialog(item);
      // Update styling + HUD count immediately.
      renderInbox(items);
    });
    inboxList.appendChild(el);
  });
}

function renderBacklog(backlog = { tasks: [] }) {
  if (!backlogList || !backlogMeta) return;
  const tasks = Array.isArray(backlog.tasks) ? backlog.tasks : [];
  const counts = {
    todo: tasks.filter(t => (t.status || 'todo') === 'todo').length,
    doing: tasks.filter(t => t.status === 'doing').length,
    blocked: tasks.filter(t => t.status === 'blocked').length,
    done: tasks.filter(t => t.status === 'done').length,
  };
  backlogMeta.textContent = `todo ${counts.todo} · doing ${counts.doing} · blocked ${counts.blocked} · done ${counts.done}`;

  const visible = [...tasks].sort((a, b) => {
    const pa = Number(a?.priority ?? 0);
    const pb = Number(b?.priority ?? 0);
    if (pb !== pa) return pb - pa;
    return String(a?.id || '').localeCompare(String(b?.id || ''));
  });

  backlogList.innerHTML = '';
  visible.forEach((t) => {
    const el = document.createElement('div');
    el.className = 'inbox-item backlog-item';

    const title = document.createElement('div');
    title.className = 'title';
    title.textContent = t.title || t.id || 'Task';

    const from = document.createElement('div');
    from.className = 'from';
    const status = (t.status || 'todo').toUpperCase();
    const pri = Number(t.priority ?? 0);
    const who = t.claimedBy ? ` · ${t.claimedBy}` : '';
    from.textContent = `${status} · pri ${pri}${who}`;

    const time = document.createElement('div');
    time.className = 'time';
    const tags = Array.isArray(t.tags) && t.tags.length ? `Tags: ${t.tags.join(', ')}` : '';
    time.textContent = tags;

    el.appendChild(title);
    el.appendChild(from);
    el.appendChild(time);

    el.title = t.notes || '';
    backlogList.appendChild(el);
  });
}

function intersects(a, b) {
  return !(a.right < b.left || a.left > b.right || a.bottom < b.top || a.top > b.bottom);
}

function layoutLabels() {
  const agents = [...nodes.values()];
  // Clear prior hiding; we'll reapply based on overlap.
  for (const el of agents) el.classList.remove('label-hidden');

  // Keep selected and hovered readable.
  const priority = (el) => {
    const role = el.querySelector('.badge')?.textContent || '';
    const roleP = role === 'MAIN' ? 3 : (role === 'SUB' ? 2 : 1);
    const st = el.dataset.status || 'idle';
    const stP = st === 'working' ? 3 : (st === 'blocked' ? 2 : 1);
    return roleP * 10 + stP;
  };

  // Highest priority first; lower priority labels will be hidden when they collide.
  // Tie-break by id for stability (prevents label hide jitter).
  agents.sort((a, b) => (priority(b) - priority(a)) || String(a.dataset.id || '').localeCompare(String(b.dataset.id || '')));

  const kept = [];
  for (const el of agents) {
    // Never hide the selected agent's label.
    if (el.classList.contains('selected')) {
      kept.push(el);
      continue;
    }

    const label = el.querySelector('.label');
    if (!label) continue;

    // Keep labels visible for hovered agents.
    if (el.matches(':hover')) {
      kept.push(el);
      continue;
    }

    const r = label.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;

    let collide = false;
    for (const k of kept) {
      const kl = k.querySelector('.label');
      if (!kl) continue;
      const kr = kl.getBoundingClientRect();
      if (intersects(r, kr)) { collide = true; break; }
    }

    if (collide) el.classList.add('label-hidden');
    else kept.push(el);
  }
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
  const raw = item.body || item.summary || '—';
  // Notes written from shell/cron often contain literal "\\n" sequences; render them as real newlines.
  const body = String(raw).replace(/\\n/g, '\n').replace(/\\t/g, '\t');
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

function openBacklog() {
  if (!backlogPanel) return;
  backlogPanel.classList.remove('hidden');
}
function closeBacklog() {
  if (!backlogPanel) return;
  backlogPanel.classList.add('hidden');
}

if (inboxDesk) inboxDesk.addEventListener('click', openInbox);
if (inboxClose) inboxClose.addEventListener('click', closeInbox);
if (backlogCabinet) backlogCabinet.addEventListener('click', openBacklog);
if (backlogClose) backlogClose.addEventListener('click', closeBacklog);

function clearDismissed() {
  try {
    localStorage.removeItem(DISMISSED_KEY);
  } catch {
    // ignore
  }
}

if (inboxClear) inboxClear.addEventListener('click', (e) => {
  e.preventDefault();
  clearDismissed();
  // Re-render on next tick() since renderInbox uses the current state snapshot.
  tick();
});

// keyboard shortcut: I to toggle inbox, B to toggle backlog
window.addEventListener('keydown', (e) => {
  const k = e.key.toLowerCase();
  if (k === 'i') {
    if (inboxPanel.classList.contains('hidden')) openInbox();
    else closeInbox();
  }
  if (k === 'b') {
    if (backlogPanel?.classList.contains('hidden')) openBacklog();
    else closeBacklog();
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

  if (wbSpend) {
    const td = stats.tokensDaily;
    const tw = stats.tokensWeekly;
    const tt = stats.tokensTotal;

    const fmt = (n) => (n === null || n === undefined) ? '—' : Number(n).toLocaleString();
    wbSpend.textContent = `${fmt(td)} / ${fmt(tw)} / ${fmt(tt)}`;
    wbSpend.title = `Today / Week / Total\n${fmt(td)} / ${fmt(tw)} / ${fmt(tt)}`;
  }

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

var currentBuildId = null;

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

  // After DOM positions settle, hide labels that are colliding (keeps scene readable with many agents).
  requestAnimationFrame(layoutLabels);

  const items = Array.isArray(data.deliverables) ? [...data.deliverables] : [];
  // Newest-first (createdAt desc), fall back to stable order.
  items.sort((a, b) => {
    const ta = a?.createdAt ? new Date(a.createdAt).getTime() : 0;
    const tb = b?.createdAt ? new Date(b.createdAt).getTime() : 0;
    return (tb - ta) || String(b?.id || '').localeCompare(String(a?.id || ''));
  });
  renderInbox(items);
  renderBacklog(data.backlog || { tasks: [] });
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
