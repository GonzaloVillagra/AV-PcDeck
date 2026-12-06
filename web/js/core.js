'use strict';
/* Shared helpers: DOM, API, toasts, bottom sheets, form controls, images. Loaded first. */

const $ = (id) => document.getElementById(id);
const h = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const vibrate = (ms = 10) => navigator.vibrate && navigator.vibrate(ms);
const ph = (name) => `<i class="ph-light ph-${esc(name)}"></i>`;

/* Connection: USB (adb reverse → same origin) or WiFi (paired LAN address + token). */
const conn = {
  base: '',  // '' = same origin (USB); 'http://192.168.x.x:8080' = WiFi
  token: localStorage.getItem('pairToken') || '',
  hosts: JSON.parse(localStorage.getItem('pairHosts') || '[]'),
};
// URL for fetch / <img>: on WiFi it points at the PC's LAN address and carries the token.
const apiUrl = (p) => (conn.base ? `${conn.base}${p}${p.includes('?') ? '&' : '?'}t=${encodeURIComponent(conn.token)}` : p);

async function api(method, url, body) {
  const headers = body ? { 'Content-Type': 'application/json', 'X-Lang': LANG } : { 'X-Lang': LANG };
  if (conn.base) headers['X-Token'] = conn.token;
  const r = await fetch(conn.base ? conn.base + url : url, { method, headers, body: body ? JSON.stringify(body) : undefined, cache: 'no-store' });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.detail || `Error ${r.status}`);
  return data;
}

/* ================= Toast ================= */
let toastTimer;
function toast(msg, err = false) {
  const el = $('toast');
  el.textContent = msg;
  el.classList.toggle('err', err);
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('show'), err ? 3200 : 1700);
}

function setChip(id, cls, text) {
  const el = $(id);
  el.classList.remove('on', 'rec');
  if (cls) el.classList.add(cls);
  el.querySelector('b').textContent = text;
}

// The palette's white follows the text color so it stays visible in light mode
const cv = (c) => (String(c).toLowerCase() === '#f5f5f4' ? 'var(--ink)' : c);
const ACCENTS = ['#34d399', '#60a5fa', '#a78bfa', '#f472b6', '#fb7185', '#fbbf24', '#f5f5f4', '#2dd4bf'];

const uid = () => Math.random().toString(36).slice(2, 10);

const muteIcon = (muted) => ph(muted ? 'speaker-simple-x' : 'speaker-simple-high');
const fmt = (v, d = 0) => (v == null ? '--' : (+v).toFixed(d));
// Bytes per second, short: [number, prefix] → '1.2M' / '340K'
const bytesParts = (b) => (b >= 1048576 ? [(b / 1048576).toFixed(1), 'M'] : [String(Math.round(b / 1024)), 'K']);
const netShort = (b) => bytesParts(b).join('');
const fmtRate = (b) => bytesParts(b).join(' ') + 'B/s';

/* ---------- Sheets ---------- */
let sheetOpen = false;
function openSheet(build) {
  const inner = $('sheet-in');
  inner.replaceChildren(h('div', 'grab'));
  build(inner);
  inner.scrollTop = 0;
  if (!sheetOpen) history.pushState({ sheet: 1 }, '');
  sheetOpen = true;
  $('scrim').classList.add('open');
  $('sheet').classList.add('open');
}
function closeSheet(fromPop = false) {
  if (!sheetOpen) return;
  sheetOpen = false;
  $('scrim').classList.remove('open');
  $('sheet').classList.remove('open');
  document.activeElement?.blur();
  if (!fromPop && history.state?.sheet) history.back();
}
$('scrim').addEventListener('click', () => closeSheet());
window.addEventListener('popstate', () => closeSheet(true));

function actButton(label, icon, cls, onClick) {
  const b = h('button', 'act ' + (cls || ''), `<span>${esc(label)}</span><span class="nub">${ph(icon)}</span>`);
  b.addEventListener('click', () => { vibrate(); onClick(b); });
  return b;
}

/* ---------- Form controls ---------- */
function fieldEl(label) { return h('div', 'field', `<span>${esc(label)}</span>`); }

function segEl(options, value, onPick) {
  const seg = h('div', 'seg');
  options.forEach(([k, l]) => {
    const b = h('button', k === value ? 'on' : '', esc(l));
    b.addEventListener('click', () => { seg.querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b)); onPick(k); });
    seg.append(b);
  });
  return seg;
}

function swatchesEl(value, onPick) {
  const sw = h('div', 'swatches');
  ACCENTS.forEach((c) => {
    const b = h('button', 'swatch' + (value === c ? ' on' : ''));
    b.style.setProperty('--c', cv(c));
    b.setAttribute('aria-label', c);
    b.addEventListener('click', () => { sw.querySelectorAll('.on').forEach((x) => x.classList.remove('on')); b.classList.add('on'); onPick(c); });
    sw.append(b);
  });
  return sw;
}

function inputEl(value, placeholder, onInput) {
  const i = h('input', 'input');
  i.value = value || '';
  i.placeholder = placeholder;
  if (onInput) i.addEventListener('input', () => onInput(i.value));
  return i;
}

// "Antes / Después" buttons: onMove(-1 | 1)
function beforeAfterRow(onMove) {
  const row = h('div', 'row');
  const l = h('button', 'pill-btn', `<b>Antes</b><span class="nub">${ph('caret-left')}</span>`); l.onclick = () => onMove(-1);
  const r = h('button', 'pill-btn', `<b>Después</b><span class="nub">${ph('caret-right')}</span>`); r.onclick = () => onMove(1);
  row.append(l, r);
  return row;
}

// Sheet footer: delete (tap twice) + save
function footEl({ onDelete, onSave, saveLabel = 'Guardar', deleteLabel = '¿Quitar?' }) {
  const foot = h('div', 'sheet-foot');
  if (onDelete) {
    const del = h('button', 'pill-btn danger', `<span class="nub" style="margin-left:-11px">${ph('trash')}</span>`);
    del.addEventListener('click', () => {
      if (!del.dataset.armed) { del.dataset.armed = 1; del.innerHTML = `<b>${esc(deleteLabel)}</b><span class="nub">${ph('trash')}</span>`; return; }
      onDelete();
    });
    foot.append(del);
  }
  const save = h('button', 'pill-btn primary grow', `<b>${esc(saveLabel)}</b><span class="nub">${ph('check')}</span>`);
  save.addEventListener('click', onSave);
  foot.append(save);
  return foot;
}

let phNames = null;
async function loadPhNames() {
  if (phNames) return phNames;
  try {
    const css = await (await fetch($('ph-css').href)).text();
    phNames = [...css.matchAll(/\.ph-light\.ph-([a-z0-9-]+):before/g)].map((m) => m[1]);
  } catch { phNames = ['app-window', 'music-notes', 'game-controller', 'film-slate', 'microphone', 'globe', 'code', 'folder', 'terminal-window', 'chat-circle']; }
  return phNames;
}

// Searchable grid of Phosphor icons: [search input, grid]. `base` = suggestions shown before typing.
function phGridEl({ base, current, placeholder, onPick }) {
  const q = h('input', 'input');
  q.placeholder = placeholder;
  q.style.marginBottom = '10px';
  const grid = h('div', 'icon-grid');
  let cur = current;
  loadPhNames().then((names) => {
    const draw = () => {
      const s = q.value.trim().toLowerCase();
      const list = [...new Set(s ? names.filter((n) => n.includes(s)) : [...base, ...names])].slice(0, 72);
      grid.replaceChildren(...list.map((n) => {
        const b = h('button', n === cur ? 'on' : '', ph(n));
        b.title = n;
        b.addEventListener('click', () => { cur = n; grid.querySelectorAll('.on').forEach((x) => x.classList.remove('on')); b.classList.add('on'); onPick(n); });
        return b;
      }));
    };
    q.addEventListener('input', draw);
    draw();
  });
  return [q, grid];
}

/* ---------- Images picked on the phone ---------- */
// Loads an image file, returns draw(img) and frees the temporary URL.
function drawFile(file, draw) {
  return new Promise((resolve, reject) => {
    const img = new Image(), url = URL.createObjectURL(file);
    img.onload = () => { try { resolve(draw(img)); } finally { URL.revokeObjectURL(url); } };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('No se pudo leer la imagen')); };
    img.src = url;
  });
}

// Phone photos are huge: shrink to 720 px on the long side and re-encode as JPEG before sending.
function fileToJpeg(file, max = 720) {
  return drawFile(file, (img) => {
    const k = Math.min(1, max / Math.max(img.width, img.height));
    const c = document.createElement('canvas');
    c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
    c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
    return c.toDataURL('image/jpeg', 0.82);
  });
}

// Icons: square crop from the centre, 192 px PNG.
function fileToPng(file, size = 192) {
  return drawFile(file, (img) => {
    const c = document.createElement('canvas');
    c.width = c.height = size;
    const s = Math.min(img.width, img.height);
    c.getContext('2d').drawImage(img, (img.width - s) / 2, (img.height - s) / 2, s, s, 0, 0, size, size);
    return c.toDataURL('image/png');
  });
}
