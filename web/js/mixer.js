'use strict';
/* Audio mixer: full mixer view and the shared fader / slider controls. */

/* ================= Mixer ================= */
const dragging = new Set();
let sessionKeys = '';
const throttles = {};

function bindSlider(range, key, onVal) {
  range._setUi = (v) => { range.value = v; range.style.setProperty('--p', v + '%'); if (onVal) onVal(v); };
  range.addEventListener('pointerdown', () => dragging.add(key));
  const end = () => setTimeout(() => dragging.delete(key), 400);
  range.addEventListener('pointerup', end);
  range.addEventListener('pointercancel', end);
  range.addEventListener('input', () => {
    range._setUi(range.value);
    if (throttles[key]) return;
    throttles[key] = requestAnimationFrame(() => { throttles[key] = 0; send({ t: 'cmd', action: 'audio.set', target: key, value: +range.value }); });
  });
  range.addEventListener('change', () => send({ t: 'cmd', action: 'audio.set', target: key, value: +range.value }));
}

// Vertical fader: drag the cap up/down (relative, no jumps); the strip row still scrolls sideways
function fader(key, onMove) {
  const f = h('div', 'fader', `<div class="fader-scale">${[100, 75, 50, 25, 0].map((n) => `<span>${n}</span>`).join('')}</div>
    <div class="fader-track"><div class="fader-fill"></div><div class="fader-cap"><i></i></div></div>`);
  const track = f.querySelector('.fader-track');
  f.tabIndex = 0;
  f.setAttribute('role', 'slider');
  f.setAttribute('aria-orientation', 'vertical');
  f.setAttribute('aria-valuemin', '0');
  f.setAttribute('aria-valuemax', '100');
  f._v = 0;
  f._set = (v) => { f._v = v; f.style.setProperty('--p', v); f.setAttribute('aria-valuenow', v); };
  const push = (v, final) => {
    v = Math.max(0, Math.min(100, Math.round(v)));
    if (v === f._v && !final) return;
    f._set(v); onMove(v);
    if (final) { send({ t: 'cmd', action: 'audio.set', target: key, value: v }); return; }
    if (throttles[key]) return;
    throttles[key] = requestAnimationFrame(() => { throttles[key] = 0; send({ t: 'cmd', action: 'audio.set', target: key, value: f._v }); });
  };
  let drag = null;
  f.addEventListener('pointerdown', (e) => {
    const r = track.getBoundingClientRect();
    // touching the track away from the cap jumps there; grabbing the cap drags from where it is
    const capY = r.bottom - (f._v / 100) * r.height;
    const start = Math.abs(e.clientY - capY) < 28 ? f._v : ((r.bottom - e.clientY) / r.height) * 100;
    drag = { y: e.clientY, v: start, h: r.height, id: e.pointerId };
    f.setPointerCapture(e.pointerId);
    f.classList.add('active');
    dragging.add(key);
    push(start);
  });
  f.addEventListener('pointermove', (e) => { if (drag && e.pointerId === drag.id) push(drag.v + ((drag.y - e.clientY) / drag.h) * 100); });
  const end = (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    drag = null; f.classList.remove('active');
    push(f._v, true);
    setTimeout(() => dragging.delete(key), 400);
  };
  f.addEventListener('pointerup', end);
  f.addEventListener('pointercancel', end);
  f.addEventListener('keydown', (e) => {
    const step = { ArrowUp: 2, ArrowRight: 2, ArrowDown: -2, ArrowLeft: -2, PageUp: 10, PageDown: -10 }[e.key];
    if (step) { e.preventDefault(); push(f._v + step, true); }
  });
  return f;
}

function channel({ key, name, volume, muted, master, i }) {
  const box = h('div', 'strip' + (master ? ' master' : '') + (muted ? ' muted' : ''));
  box.dataset.key = key;
  box.innerHTML = `<span class="strip-tag">${master ? 'MST' : 'CH ' + String(i).padStart(2, '0')}</span><span class="strip-val"></span>`;
  const val = box.querySelector('.strip-val');
  const fd = fader(key, (v) => { val.textContent = v; });
  const mute = h('button', 'mute' + (muted ? ' on' : ''), muteIcon(muted));
  mute.setAttribute('aria-label', 'Silenciar ' + name);
  fd.setAttribute('aria-label', 'Volumen ' + name);
  const nm = h('span', 'strip-name');
  nm.textContent = name;
  nm.title = name;
  box.append(fd, mute, nm);
  const setUi = (v) => { fd._set(v); val.textContent = v; };
  setUi(volume);
  mute.addEventListener('click', () => { vibrate(); send({ t: 'cmd', action: 'audio.mute', target: key }); });
  box._set = (v, m) => {
    box.classList.toggle('muted', m);
    mute.classList.toggle('on', m);
    mute.innerHTML = muteIcon(m);
    if (!dragging.has(key)) setUi(v);
  };
  return box;
}

// Horizontal row: list view of the full mixer, and the mini mixer widget (cls 'mm-row')
function channelRow({ key, name, volume, muted, master }, cls = 'mm-row line') {
  const r = h('div', cls + (master ? ' master' : ''));
  r.dataset.key = key;
  r.innerHTML = '<span class="mm-name"></span><input type="range" min="0" max="100" class="mini"><b class="mm-val"></b><button class="mm-mute"></button>';
  r.querySelector('.mm-name').textContent = name;
  const inp = r.querySelector('input'), mute = r.querySelector('.mm-mute');
  inp.setAttribute('aria-label', 'Volumen ' + name);
  mute.setAttribute('aria-label', 'Silenciar ' + name);
  bindSlider(inp, key, (v) => { r.querySelector('.mm-val').textContent = v; });
  mute.addEventListener('click', () => { vibrate(); send({ t: 'cmd', action: 'audio.mute', target: key }); });
  r._set = (v, m) => {
    r.classList.toggle('muted', m);
    mute.innerHTML = muteIcon(m);
    if (!dragging.has(key)) inp._setUi(v);
  };
  r._set(volume, muted);
  return r;
}

let mixView = localStorage.mixView === 'h' ? 'h' : 'v';
function paintMixView() {
  $('mix-view').replaceChildren(segEl([['v', 'Vertical · consola'], ['h', 'Horizontal']], mixView, (v) => {
    mixView = v; localStorage.mixView = v; vibrate(6);
    $('mixer-master').replaceChildren(); $('mixer-sessions').replaceChildren(); sessionKeys = '';
    document.querySelector('#view-mixer .console').classList.toggle('list', v === 'h');
    if (lastAudio) renderAudio(lastAudio);
  }));
  document.querySelector('#view-mixer .console').classList.toggle('list', mixView === 'h');
}

function deviceIcon(name) {
  const n = name.toLowerCase();
  if (/auricular|headphone|headset|cascos|buds/.test(n)) return 'headphones';
  if (/monitor|display|hdmi|amd high definition|nvidia high definition|\btv\b|television/.test(n)) return 'monitor';
  return 'speaker-hifi';
}

function renderAudio(a) {
  const masterBox = $('mixer-master');
  const mk = mixView === 'h' ? channelRow : channel;
  if (!masterBox.firstChild) masterBox.append(mk({ key: 'master', name: 'General', master: true, i: 0, ...a.master }));
  else masterBox.firstChild._set(a.master.volume, a.master.muted);

  const list = $('mixer-sessions');
  const keys = a.sessions.map((s) => s.key).join('|');
  if (keys !== sessionKeys) {
    sessionKeys = keys;
    list.replaceChildren(...(a.sessions.length
      ? a.sessions.map((s, i) => mk({ ...s, i: i + 1 }))
      : [h('div', 'empty-note', 'Ninguna app está reproduciendo audio')]));
  } else {
    a.sessions.forEach((s) => list.querySelector(`[data-key="${CSS.escape(s.key)}"]`)?._set(s.volume, s.muted));
  }

  $('mixer-devices').replaceChildren(...a.devices.map((d) => {
    const b = h('button', 'dev' + (d.default ? ' on' : ''), `<span class="well">${ph(deviceIcon(d.name))}</span><span>${esc(d.name)}</span><i class="ph-light ph-check check"></i>`);
    b.addEventListener('click', () => { vibrate(); send({ t: 'cmd', action: 'audio.output', id: d.id }); });
    return b;
  }));

  updateMiniMixers(a);
}
