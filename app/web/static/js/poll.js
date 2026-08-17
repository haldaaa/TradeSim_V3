/* TradeSim — polling JS (vanilla, no dependencies) */

const STATUS_LABELS = {
  idle: 'IDLE', running: 'EN COURS', paused: 'PAUSÉ', stopped: 'ARRÊTÉ'
};
const STATUS_CLASSES = {
  idle: 'badge-idle', running: 'badge-running', paused: 'badge-paused', stopped: 'badge-stopped'
};

// ── Status + stats ──────────────────────────────────────────────────────────

async function pollStatus() {
  try {
    const r = await fetch('/api/status');
    if (!r.ok) return;
    const d = await r.json();

    const badge = document.getElementById('status-badge');
    if (badge) {
      badge.textContent = STATUS_LABELS[d.status] || d.status;
      badge.className = 'badge ' + (STATUS_CLASSES[d.status] || '');
    }

    setText('current-tick',     d.current_tick ?? '—');
    setText('stat-companies',   d.active_companies ?? '—');
    setText('stat-suppliers',   d.active_suppliers ?? '—');
    setText('stat-transactions',d.total_transactions ?? '—');
    setText('stat-events',      d.total_events ?? '—');

    updateButtons(d.status);
  } catch (_) {}
}

// ── Journal ─────────────────────────────────────────────────────────────────

let lastLogId = 0;

async function pollLogs() {
  try {
    const r = await fetch('/api/logs?limit=50');
    if (!r.ok) return;
    const logs = await r.json();

    const container = document.getElementById('journal');
    if (!container) return;

    // Only render new entries (avoid full re-render flicker)
    const newLogs = logs.filter(l => l.id > lastLogId);
    if (newLogs.length === 0) return;

    // Prepend newest entries at top
    newLogs.forEach(log => {
      const el = document.createElement('div');
      el.className = `log-entry log-${log.level}`;
      // Chip par type : événement (warning/error) vs transaction courante
      const isEvent = log.level === 'warning' || log.level === 'error';
      const chip = isEvent ? '<span class="log-chip chip-event">⚠ Événement</span>' : '';
      // The tick number is the door to the exploration: one click opens
      // everything that happened during that tick.
      el.innerHTML = `
        <a class="log-tick" href="/ticks/${log.tick_number}"
           title="Voir tout le tick ${log.tick_number}">#${log.tick_number}</a>
        ${chip}
        <span class="log-msg">${escapeHtml(log.message)}</span>
      `;
      container.prepend(el);
    });

    lastLogId = Math.max(...logs.map(l => l.id));

    // Keep at most 100 entries in DOM
    while (container.children.length > 100) {
      container.removeChild(container.lastChild);
    }
  } catch (_) {}
}

// ── Simulation controls ──────────────────────────────────────────────────────

async function simAction(action) {
  const method = 'POST';
  const url = `/api/simulation/${action}`;
  try {
    const r = await fetch(url, { method });
    if (!r.ok) {
      const err = await r.json();
      alert(err.detail || 'Erreur');
      return;
    }
    await pollStatus();
  } catch (_) {}
}

// ── Helpers ──────────────────────────────────────────────────────────────────

function setText(id, value) {
  const el = document.getElementById(id);
  if (el) el.textContent = value;
}

function escapeHtml(str) {
  return str.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

function updateButtons(status) {
  const show = id => { const el=document.getElementById(id); if(el) el.style.display=''; };
  const hide = id => { const el=document.getElementById(id); if(el) el.style.display='none'; };

  hide('btn-start'); hide('btn-pause'); hide('btn-resume'); hide('btn-stop');

  if (status === 'idle' || status === 'stopped') show('btn-start');
  if (status === 'running') { show('btn-pause'); show('btn-stop'); }
  if (status === 'paused')  { show('btn-resume'); show('btn-stop'); }
}

// ── Entry point ───────────────────────────────────────────────────────────────

function pollAll() {
  pollStatus();
  pollLogs();
}
