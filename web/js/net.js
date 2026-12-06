'use strict';
/* Connection to the PC: USB or paired WiFi, WebSocket, commands. Server messages: see `handlers` in boot.js. */

/* ================= WebSocket ================= */
let ws = null, retry = 0, retryTimer = null, connecting = false;
// What the PC offers (features turned on at install, GPU found). null until the first connection.
let pcConfig = null;
const pcHas = (feature) => pcConfig?.features?.[feature] !== false;
function loadPcConfig() {
  api('GET', '/api/config').then((c) => {
    pcConfig = c;
    // No language picked on this device yet: use the one chosen in /setup on the PC.
    if (!localStorage.getItem('lang') && LANGS.includes(c.language)) {
      localStorage.setItem('lang', c.language);
      if (c.language !== LANG) return location.reload();
    }
    maybeOpenDeviceWizard();
  }).catch(() => {});
}

// Is the PC answering at this base? '' = USB / same origin.
async function probe(base) {
  try {
    const r = await fetch(base ? `${base}/api/ping?t=${encodeURIComponent(conn.token)}` : '/api/ping', { cache: 'no-store', signal: AbortSignal.timeout(1800) });
    return r.ok;
  } catch { return false; }
}

// Try USB and every paired WiFi address at once; USB wins when both answer.
async function pickBase() {
  // Opened by IP on WiFi: only that address. Opened as localhost (the installed app): USB first, then WiFi.
  const local = ['localhost', '127.0.0.1'].includes(location.hostname);
  const cands = local ? ['', ...(conn.token ? conn.hosts.map((x) => 'http://' + x) : [])] : [location.origin];
  const ok = await Promise.all(cands.map(probe));
  const i = ok.indexOf(true);
  return i < 0 ? null : cands[i];
}

// While plugged in by USB: remember the token and the PC's WiFi addresses for later.
async function pairOverUsb() {
  try {
    const p = await api('GET', '/api/pair');
    conn.token = p.token; conn.hosts = p.hosts;
    localStorage.setItem('pairToken', p.token);
    localStorage.setItem('pairHosts', JSON.stringify(p.hosts));
  } catch { /* opened by IP: nothing to pair */ }
}

async function connect() {
  if (connecting || (ws && ws.readyState <= 1)) return;
  clearTimeout(retryTimer);
  connecting = true;
  const base = await pickBase();
  connecting = false;
  if (base == null) {
    setChip('st-conn', '', conn.token ? 'Buscando PC' : 'Offline');
    retryTimer = setTimeout(connect, Math.min(5000, 600 * 2 ** retry++));
    return;
  }
  const changed = base !== conn.base;
  conn.base = base;
  ws = new WebSocket(base ? `${base.replace(/^http/, 'ws')}/ws?lang=${LANG}&t=${encodeURIComponent(conn.token)}` : `ws://${location.host}/ws?lang=${LANG}`);
  ws.onopen = () => {
    retry = 0;
    setChip('st-conn', 'on', base ? 'WiFi' : 'USB');
    document.body.classList.remove('offline');
    if (!base) pairOverUsb();
    reportActivity(true);
    sendPrefs();
    loadPcConfig();
    if (changed || !desks.length) loadDesktops();  // image URLs depend on USB vs WiFi
    loadApps();
  };
  ws.onclose = () => {
    document.body.classList.add('offline');  // with the bars hidden, the handle turns red
    setChip('st-conn', '', 'Offline');
    setChip('st-obs', '', 'OBS');
    retryTimer = setTimeout(connect, Math.min(5000, 300 * 2 ** retry++));
  };
  ws.onerror = () => ws.close();
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    (handlers[m.t] || (() => {}))(m);
  };
}
// On WiFi, check every 8 s whether the cable got plugged in: USB is faster and more reliable.
setInterval(async () => {
  if (conn.base && ws && ws.readyState === 1 && await probe('')) { toast('Cable detectado: cambiando a USB'); ws.close(); }
}, 8000);

function send(obj) {
  if (ws && ws.readyState === 1) { ws.send(JSON.stringify(obj)); return true; }
  toast('Sin conexión con el PC', true);
  return false;
}

const pending = new Map();

function flash(el, cls) {
  if (cls === 'err') vibrate([18, 40, 18]);
  el.classList.remove(cls); void el.offsetWidth;
  el.classList.add(cls);
  setTimeout(() => el.classList.remove(cls), 420);
}
