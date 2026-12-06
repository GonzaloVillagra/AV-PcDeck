'use strict';
/* Deck widgets: buttons, app shortcuts, mini mixers, stats, weather, photo backgrounds. */

/* ---------- Widgets ---------- */
function buildWidget(w, d) {
  const span = w.size === 2 ? ' span-2' : (w.square && ['button', 'app', 'stats'].includes(w.type) ? ' sq' : (w.tall && w.type === 'weather' ? ' tall' : ''));
  if (w.type === 'button') {
    const a = w.action || {};
    const el = h('button', 'key shell' + span);
    el.dataset.id = w.id;
    el.dataset.act = `${a.type}:${a.op || a.key || ''}`;
    el.style.setProperty('--c', cv(w.color || d.color || '#34d399'));
    el.innerHTML = `<div class="core"><span class="well">${deckIcon(w.icon)}</span>
      <div class="key-txt"><div class="key-label">${esc(w.label)}</div>${w.hint ? `<div class="key-hint">${esc(w.hint)}</div>` : ''}</div>
      ${w.size === 2 ? `<span class="key-arrow">${ph('arrow-up-right')}</span>` : ''}</div>`;
    el.addEventListener('click', () => {
      vibrate();
      if (send({ t: 'cmd', action: 'deck.press', desk: d.id, id: w.id })) pending.set(w.id, el);
    });
    applyBg(el, w);
    return el;
  }
  if (w.type === 'app') {
    const app = appsList.find((x) => x.id === w.app);
    const el = h('button', 'key shell app-key' + span);
    el.dataset.app = w.app;
    el.style.setProperty('--c', cv(app?.accent || '#a8a29e'));
    el.innerHTML = `<div class="core"><span class="well app-well">${app ? appIcon(app) : ph('app-window')}<span class="app-run"></span></span>
      <div class="key-txt"><div class="key-label">${esc(app ? app.name : 'Programa eliminado')}</div><div class="key-hint app-state">Abrir</div></div></div>`;
    el.addEventListener('click', () => {
      vibrate();
      if (!app) return toast('Ese programa ya no está en Apps', true);
      if (send({ t: 'cmd', action: running[app.id] ? 'app.focus' : 'app.open', id: app.id })) pending.set(app.id, el);
    });
    applyBg(el, w);
    return el;
  }
  if (w.type === 'mixer') {
    const el = h('div', 'shell mini-mix span-2' + (w.view === 'v' ? ' vertical' : ''));
    el.dataset.wid = w.id;
    el._w = w;
    el.innerHTML = `<div class="core"><div class="wid-head">${ph('sliders-horizontal')}<span>Mixer</span></div><div class="mm-rows"><div class="hint-txt">Esperando audio…</div></div></div>`;
    return el;
  }
  if (w.type === 'stats') {
    const kind = STAT_KINDS[w.kind] ? w.kind : 'all';
    const el = h('div', 'shell mini-stats k-' + kind + span);
    const cells = span === ' sq' ? STAT_KINDS[kind].cells.slice(0, 1) : STAT_KINDS[kind].cells;
    el.innerHTML = `<div class="core">${span === ' sq' ? '' : `<div class="wid-head">${ph(STAT_KINDS[kind].icon)}<span>${STAT_KINDS[kind].name}</span></div>`}${cells.map(([label, big, small]) =>
      `<div class="ms${span === ' sq' ? ' fps-only' : ''}"><span>${label}</span><b data-s="${big}">--</b><small data-s="${small}"></small></div>`).join('')}</div>`;
    if (lastTele) setTimeout(() => updateStats(lastTele));
    return el;
  }
  if (w.type === 'weather') {
    const el = h('div', 'shell weather' + span);
    el._w = w;
    el.innerHTML = `<div class="core"><div class="hint-txt">${w.lat == null ? 'Mantén presionado para elegir ciudad' : 'Cargando clima…'}</div></div>`;
    if (w.lat != null) loadWeather(w).then((x) => paintWeather(el, x)).catch(() => paintWeather(el, null));
    return el;
  }
  return h('div', 'shell', '<div class="core hint-txt">Widget desconocido</div>');
}

function paintDeckState() {
  document.querySelectorAll('#deck-grid [data-app]').forEach((el) => {
    const on = !!running[el.dataset.app];
    el.classList.toggle('running', on);
    const s = el.querySelector('.app-state');
    if (s) s.textContent = on ? 'Abierto · traer al frente' : 'Abrir';
  });
  if (lastAudio) document.querySelectorAll('#deck-grid [data-act="audio:mic_mute_toggle"]').forEach((el) => el.classList.toggle('lit', lastAudio.mic_muted === true));
}

function mixerChannels(w, a) {
  const all = [{ key: 'master', name: 'General', volume: a.master.volume, muted: a.master.muted }, ...a.sessions];
  if (!w.channels?.length) return all.slice(0, 5);
  return w.channels.map((k) => all.find((c) => c.key === k) || { key: k, name: k.replace(/\.exe$/, ''), volume: 0, muted: false, idle: true });
}

function updateMiniMixers(a) {
  lastAudio = a;
  document.querySelectorAll('#deck-grid .mini-mix').forEach((el) => {
    const chans = mixerChannels(el._w, a);
    const vertical = el.classList.contains('vertical');
    const sig = (vertical ? 'v:' : '') + chans.map((c) => c.key + (c.idle ? '!' : '')).join('|');
    const rows = el.querySelector('.mm-rows');
    if (el._sig !== sig) {
      el._sig = sig;
      if (vertical) rows.className = 'mm-rows console-strips';
      rows.replaceChildren(...chans.map((c, i) => miniChannel(c, i, vertical)));
    }
    chans.forEach((c) => rows.querySelector(`[data-key="${CSS.escape(c.key)}"]`)?._set(c.volume, !!c.muted));
  });
  paintDeckState();
}

// One channel of a mini mixer: console strip (vertical) or slider row, same controls as the full mixer.
function miniChannel(c, i, vertical) {
  const ch = { key: c.key, name: c.key === 'master' ? 'General' : c.name, volume: c.volume, muted: !!c.muted };
  if (!vertical) return channelRow(ch, 'mm-row' + (c.idle ? ' idle' : ''));
  const strip = channel({ ...ch, master: c.key === 'master', i });
  strip.classList.toggle('idle', !!c.idle);
  return strip;
}

// Monitoring widgets: each cell = [label, big value, small line]
const STAT_KINDS = {
  pc: { name: 'Monitoreo PC', icon: 'cpu', cells: [['CPU', 'cpu', 'cpu_ghz'], ['RAM', 'ram', 'ram_pct'], ['TEMP CPU', 'cpu_tbig', 'cpu_w'], ['RED', 'net_down', 'net_up']] },
  game: { name: 'Gamer', icon: 'game-controller', cells: [['FPS', 'fps', 'fps_app'], ['VRAM', 'vram', 'gpu_use'], ['TEMP GPU', 'gpu_tbig', 'hot_spot'], ['CONSUMO', 'power', 'power_split']] },
  all: { name: 'Métricas', icon: 'gauge', cells: [['FPS', 'fps', 'fps_app'], ['CPU', 'cpu', 'cpu_temp'], ['GPU', 'gpu', 'gpu_temp'], ['RAM', 'ram', 'ram_pct']] },
};

function updateStats(t) {
  lastTele = t;
  const vals = {
    cpu: t.cpu == null ? '--' : Math.round(t.cpu) + '%', cpu_temp: t.cpu_temp == null ? '' : Math.round(t.cpu_temp) + '°C',
    gpu: t.gpu_load == null ? '--' : Math.round(t.gpu_load) + '%', gpu_temp: t.gpu_temp == null ? '' : Math.round(t.gpu_temp) + '°C',
    ram: t.ram_used == null ? '--' : t.ram_used.toFixed(1) + 'G', ram_pct: t.ram_pct == null ? '' : Math.round(t.ram_pct) + '%',
    fps: t.fps == null ? '--' : Math.round(t.fps), fps_app: t.fps_app ? t.fps_app.replace(/\.exe$/i, '') : '',
    cpu_ghz: t.cpu_mhz ? (t.cpu_mhz / 1000).toFixed(1) + ' GHz' : '',
    cpu_tbig: t.cpu_temp == null ? '--' : Math.round(t.cpu_temp) + '°', cpu_w: t.cpu_power == null ? '' : Math.round(t.cpu_power) + ' W',
    net_down: t.net_down == null ? '--' : '↓' + netShort(t.net_down), net_up: t.net_up == null ? '' : '↑ ' + netShort(t.net_up) + 'B/s',
    vram: t.gpu_vram == null ? '--' : Math.round(t.gpu_vram) + '%', gpu_use: t.gpu_vram_gb != null ? t.gpu_vram_gb + ' GB' : (t.gpu_load == null ? '' : 'GPU ' + Math.round(t.gpu_load) + '%'),
    gpu_tbig: t.gpu_temp == null ? '--' : Math.round(t.gpu_temp) + '°', hot_spot: t.gpu_hotspot == null ? '' : 'Hotspot ' + Math.round(t.gpu_hotspot) + '°',
    power: t.gpu_power == null && t.cpu_power == null ? '--' : Math.round((t.gpu_power || 0) + (t.cpu_power || 0)) + ' W',
    power_split: t.gpu_power == null ? '' : `GPU ${Math.round(t.gpu_power)} W`,
  };
  document.querySelectorAll('#deck-grid .mini-stats [data-s]').forEach((el) => { el.textContent = vals[el.dataset.s] ?? ''; });
}

/* ---------- Photo backgrounds ---------- */
const bgCss = (w) => {
  const a = w.bg_dim ?? 0.45;
  return `linear-gradient(180deg, rgba(5,5,5,${a * 0.7}) 0%, rgba(5,5,5,${Math.min(0.95, a + 0.2)}) 100%), url("${apiUrl('/api/bg/' + encodeURIComponent(w.bg))}")`;
};
function applyBg(el, w) {
  if (!w.bg) return;
  el.classList.add('has-bg');
  el.querySelector('.core').style.backgroundImage = bgCss(w);
}

/* ---------- Weather (Open-Meteo via the PC) ---------- */
const WMO = [
  [[0], 'Despejado', 'sun', 'moon'], [[1], 'Mayormente despejado', 'cloud-sun', 'cloud-moon'], [[2], 'Parcialmente nublado', 'cloud-sun', 'cloud-moon'],
  [[3], 'Nublado', 'cloud'], [[45, 48], 'Niebla', 'cloud-fog'], [[51, 53, 55], 'Llovizna', 'cloud-rain'], [[56, 57], 'Llovizna helada', 'cloud-snow'],
  [[61, 63, 65], 'Lluvia', 'cloud-rain'], [[66, 67], 'Lluvia helada', 'cloud-snow'], [[71, 73, 75, 77], 'Nieve', 'snowflake'],
  [[80, 81, 82], 'Chubascos', 'cloud-rain'], [[85, 86], 'Chubascos de nieve', 'cloud-snow'], [[95, 96, 99], 'Tormenta', 'cloud-lightning'],
];
function wmo(code, day = true) {
  const m = WMO.find((x) => x[0].includes(code)) || [[], 'Sin datos', 'cloud'];
  return { text: m[1], icon: !day && m[3] ? m[3] : m[2] };
}
const weatherCache = new Map();
async function loadWeather(w, force = false) {
  const k = `${(+w.lat).toFixed(2)},${(+w.lon).toFixed(2)}`;
  const hit = weatherCache.get(k);
  if (hit && !force && Date.now() - hit.t < 600000) return hit.p;
  const p = api('GET', `/api/weather?lat=${encodeURIComponent(w.lat)}&lon=${encodeURIComponent(w.lon)}`);
  weatherCache.set(k, { t: Date.now(), p });
  p.catch(() => weatherCache.delete(k));
  return p;
}
const deg = (v) => (v == null ? '--' : Math.round(v) + '°');
function paintWeather(el, x) {
  const w = el._w, core = el.querySelector('.core');
  if (!x) { core.innerHTML = `<div class="hint-txt">${ph('cloud-slash')} Sin datos del clima · ${esc(w.place || '')}</div>`; return; }
  const now = wmo(x.code, x.is_day);
  el.style.setProperty('--c', cv(x.is_day ? '#fbbf24' : '#a78bfa'));
  if (w.tall && w.size !== 2) {
    const dayName = (iso) => new Date(iso + 'T12:00').toLocaleDateString(LANG, { weekday: 'short' }).replace('.', '');
    // Fixed 2-row box: content is laid out to fit; strips scroll sideways, extras hide when short
    core.innerHTML = `<div class="wx-tall">
      <div class="wx-head"><span class="wx-ico">${ph(now.icon)}</span><div><b class="wx-temp">${deg(x.temp)}</b><div class="wx-place">${esc(w.place || '')}</div></div></div>
      <div class="wx-sub">${esc(now.text)} · sens. ${deg(x.feels)}</div>
      <div class="wx-facts"><span>${ph('thermometer')} ${deg(x.max)}/${deg(x.min)}</span><span>${ph('umbrella')} ${Math.round(x.rain ?? 0)}%</span><span>${ph('drop')} ${Math.round(x.humidity)}%</span><span>${ph('wind')} ${Math.round(x.wind)} km/h</span></div>
      <div class="wx-strip">${x.hours.map((hh) => { const c = wmo(hh.code, hh.is_day); return `<div><small>${esc(hh.time.replace(':00', 'h'))}</small>${ph(c.icon)}<b>${deg(hh.temp)}</b></div>`; }).join('')}</div>
      ${x.days?.length ? `<div class="wx-strip days">${x.days.map((dd) => { const c = wmo(dd.code, true); return `<div><small>${esc(dayName(dd.date))}</small>${ph(c.icon)}<b>${deg(dd.max)}</b></div>`; }).join('')}</div>` : ''}
    </div>`;
  } else if (w.size === 2) {
    core.innerHTML = `<div class="wx-top"><span class="wx-ico">${ph(now.icon)}</span>
      <div class="wx-main"><b class="wx-temp">${deg(x.temp)}</b><span>${esc(now.text)}</span></div>
      <div class="wx-side"><div class="wx-place">${ph('map-pin')} ${esc(w.place || '')}</div><div>${deg(x.max)} / ${deg(x.min)}</div><div>${ph('drop')} ${Math.round(x.humidity)}% · ${ph('wind')} ${Math.round(x.wind)} km/h</div></div></div>
      <div class="wx-hours">${x.hours.map((hh) => { const c = wmo(hh.code, hh.is_day); return `<div><small>${esc(hh.time)}</small>${ph(c.icon)}<b>${deg(hh.temp)}</b>${hh.rain >= 30 ? `<em>${hh.rain}%</em>` : '<em></em>'}</div>`; }).join('')}</div>`;
  } else {
    core.innerHTML = `<div class="wx-mini"><div class="wx-head"><span class="wx-ico">${ph(now.icon)}</span><b class="wx-temp">${deg(x.temp)}</b></div>
      <div class="wx-place">${esc(w.place || '')}</div><div class="wx-sub">${deg(x.max)} / ${deg(x.min)} · ${esc(now.text)}</div></div>`;
  }
}
setInterval(() => document.querySelectorAll('#deck-grid .weather').forEach((el) => {
  if (el._w.lat != null) loadWeather(el._w).then((x) => paintWeather(el, x)).catch(() => {});
}), 600000);
