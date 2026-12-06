'use strict';
/* App shell: views, wake lock, activity, menu, bars, appearance. */

/* ================= Navigation ================= */
// Bottom bar = custom desktops. Apps / Mixer / FPS live behind the topbar menu.
const VIEWS = ['deck', 'apps', 'mixer', 'fps'];
let view = 'deck';
function showView(name) {
  view = VIEWS.includes(name) ? name : 'deck';
  document.querySelectorAll('.view').forEach((v) => v.classList.toggle('active', v.id === 'view-' + view));
  localStorage.setItem('tab', view);
  if (view === 'fps') requestAnimationFrame(drawSpark);
  $('btn-add').hidden = view !== 'deck';
  paintNavGlow();
  if (typeof paintDeskBg === 'function' && desks.length) paintDeskBg();
  window.scrollTo({ top: 0 });
}
document.querySelectorAll('[data-back]').forEach((b) => b.addEventListener('click', () => { vibrate(6); showView('deck'); }));

/* ================= Wake Lock ================= */
let wakeLock = null;
async function requestWake() {
  if (!('wakeLock' in navigator)) { setChip('st-wake', '', 'Sin soporte'); return; }
  if (wakeLock || document.visibilityState !== 'visible') return;
  try {
    wakeLock = await navigator.wakeLock.request('screen');
    setChip('st-wake', 'on', 'Activa');
    wakeLock.addEventListener('release', () => { wakeLock = null; setChip('st-wake', '', 'Pantalla'); });
  } catch {
    setChip('st-wake', '', 'Toca');
  }
}
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') { requestWake(); connect(); }
  reportActivity();
});

// Tells the PC whether anyone is looking: it reads sensors every 0.5 s while active, every 2 s while idle
// and not at all (FPS capture off) while the app is hidden.
let lastActivity = '';
function reportActivity(force) {
  const state = document.hidden ? 'hidden' : document.body.classList.contains('idle') ? 'idle' : 'active';
  const open = ws && ws.readyState === 1;
  if ((state === lastActivity && !force) || !open) return;
  lastActivity = state;
  ws.send(JSON.stringify({ action: 'activity', state }));
}

document.addEventListener('pointerdown', requestWake, { passive: true });

function toggleFullscreen() {
  if (document.fullscreenElement) document.exitFullscreen();
  else document.documentElement.requestFullscreen({ navigationUI: 'hide' }).catch(() => {});
}

function openMenu() {
  openSheet((root) => {
    const d = curDesk();
    root.append(h('div', 'sheet-head', `<span class="well big" style="--c:${cv(esc(d?.color || '#34d399'))}">${deckIcon(d?.icon)}</span><div style="min-width:0"><div class="sheet-title">${esc(d?.name || 'AV PcDeck')}</div><div class="sheet-sub">${desks.length} escritorio${desks.length === 1 ? '' : 's'}</div></div>`));
    const go = (v) => () => { closeSheet(); showView(v); };
    const list = h('div', 'actions');
    list.append(
      actButton('Programas', 'app-window', '', go('apps')),
      actButton('Biblioteca de imágenes', 'images', '', () => { closeSheet(); setTimeout(openLibrary, 260); }),
      actButton('Apariencia · temas', 'palette', '', () => { closeSheet(); setTimeout(openAppearance, 260); }),
      actButton('Dispositivo', 'device-mobile-speaker', '', () => { closeSheet(); setTimeout(openDeviceWizard, 260); }),
      actButton('Mezclador de audio', 'sliders-horizontal', '', go('mixer')),
      actButton('Rendimiento · FPS', 'gauge', '', go('fps')),
    );
    const list2 = h('div', 'actions');
    list2.style.marginTop = '14px';
    list2.append(
      actButton(deckEditing ? 'Terminar edición' : `Editar «${d?.name || ''}»`, deckEditing ? 'check' : 'pencil-simple', '', () => { closeSheet(); showView('deck'); toggleDeckEdit(); }),
      actButton('Nuevo escritorio', 'plus', 'go', () => { closeSheet(); setTimeout(newDesk, 260); }),
      ...(window.top === window && matchMedia('(hover: hover) and (pointer: fine)').matches
        ? [actButton('Vista teléfono (PC)', 'device-mobile', '', () => { location.href = '/phone.html'; })] : []),
      actButton(document.fullscreenElement ? 'Salir de pantalla completa' : 'Pantalla completa', document.fullscreenElement ? 'arrows-in' : 'arrows-out', '', () => { closeSheet(); toggleFullscreen(); }),
    );
    root.append(list, list2);
  });
}
$('btn-menu').addEventListener('click', () => { vibrate(6); openMenu(); });

// Collapsible bars: hide top bar + desktops bar so the desktop fills the screen; a small handle brings them back.
function setBars(off) {
  document.body.classList.toggle('bars-off', off);
  localStorage.setItem('barsOff', off ? '1' : '0');
  if (!off) requestAnimationFrame(paintNavGlow);
}
$('btn-bars').addEventListener('click', () => { vibrate(6); setBars(true); });
$('bars-handle').addEventListener('click', () => { vibrate(6); setBars(false); });

/* Appearance: theme (glass / cyber / retro) + light/dark mode. Cyberpunk is dark-only. */
const THEMES = [
  { id: 'glass', name: 'Glass', sub: 'Vidrio sobre negro OLED', sw: ['#050505', '#34d399', '#a78bfa', '#60a5fa'] },
  { id: 'cyber', name: 'Cyberpunk', sub: 'Neón, terminal, solo oscuro', sw: ['#0d0d0d', '#2bff88', '#ff3df0', '#22e6ff'] },
  { id: 'retro', name: 'Retro', sub: 'Arcade de los 90, pixel', sw: ['#1b0f33', '#ff69b4', '#ccff00', '#00bfff'] },
];
const appearance = { theme: localStorage.getItem('theme') || 'glass', mode: localStorage.getItem('mode') || 'dark' };
function applyAppearance(animate = false) {
  if (animate && document.startViewTransition && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    document.startViewTransition(() => applyAppearance());
    return;
  }
  const root = document.documentElement;
  root.dataset.theme = appearance.theme;
  root.dataset.mode = appearance.theme === 'cyber' ? 'dark' : appearance.mode;
  localStorage.setItem('theme', appearance.theme);
  localStorage.setItem('mode', appearance.mode);
  $('btn-mode').querySelector('i').className = 'ph-light ph-' + (root.dataset.mode === 'light' ? 'sun' : 'moon');
  requestAnimationFrame(() => {
    document.querySelector('meta[name=theme-color]').content = getComputedStyle(root).getPropertyValue('--bg').trim();
    paintNavGlow();
    if (view === 'fps') drawSpark();
  });
}
// Add lives in the top bar, so the grid only holds real boxes (rows stay exact)
$('btn-add').addEventListener('click', () => { vibrate(); if (curDesk()) openAddWidget(curDesk()); });
$('btn-mode').addEventListener('click', () => {
  vibrate(6);
  if (appearance.theme === 'cyber') return toast('Cyberpunk es solo oscuro');
  appearance.mode = appearance.mode === 'light' ? 'dark' : 'light';
  applyAppearance(true);
});
function openAppearance() {
  openSheet((root) => {
    root.append(h('div', 'sheet-head', `<span class="well big" style="--c:var(--violet)">${ph('palette')}</span><div><div class="sheet-title">Apariencia</div><div class="sheet-sub">Tema y modo claro / oscuro</div></div>`));
    const ft = fieldEl('Tema');
    const cards = h('div', 'theme-cards');
    const paintCards = () => cards.replaceChildren(...THEMES.map((t) => {
      const c = h('button', 'theme-card shell' + (t.id === appearance.theme ? ' on' : ''), `<div class="core" data-theme-preview="${t.id}">
        <span class="tc-sw">${t.sw.map((x) => `<i style="background:${x}"></i>`).join('')}</span>
        <b>${esc(t.name)}</b><small>${esc(t.sub)}</small>${t.id === appearance.theme ? `<span class="tc-on">${ph('check')}</span>` : ''}</div>`);
      c.addEventListener('click', () => { vibrate(); appearance.theme = t.id; applyAppearance(true); paintCards(); paintMode(); });
      return c;
    }));
    ft.append(cards);
    const fm = fieldEl('Modo');
    const modeBox = h('div');
    const paintMode = () => modeBox.replaceChildren(appearance.theme === 'cyber'
      ? h('div', 'hint-txt', 'Cyberpunk solo existe en oscuro.')
      : segEl([['dark', 'Oscuro'], ['light', 'Claro']], appearance.mode, (v) => { appearance.mode = v; applyAppearance(true); }));
    fm.append(modeBox, h('div', 'hint-txt', 'También con el botón de sol / luna de arriba. Se guarda en este teléfono.'));
    const fl = fieldEl('Idioma');
    fl.append(segEl([['es', 'Español'], ['en', 'English']], LANG, setLang));
    root.append(ft, fm, fl);
    paintCards(); paintMode();
  });
}

let idleT;
const wake = () => {
  document.body.classList.remove('idle'); reportActivity(); clearTimeout(idleT);
  idleT = setTimeout(() => { document.body.classList.add('idle'); reportActivity(); }, 10000);
};
['pointerdown', 'keydown', 'wheel'].forEach((e) => addEventListener(e, wake, { passive: true }));
