'use strict';
/* Deck: custom desktops, bottom bar, pager, swipe, drag to reorder. */

/* ================= Deck: custom desktops ================= */
function deckIcon(icon) {
  if (!icon) return ph('circle');
  if (icon.startsWith('ph:')) return ph(icon.slice(3));
  if (icon.startsWith('img:')) return `<img class="icon-img" src="${apiUrl('/api/library/' + encodeURIComponent(icon.slice(4)))}" alt="">`;
  return `<span class="emo">${esc(icon)}</span>`;
}
const globRe = (g) => new RegExp('^' + g.toLowerCase().replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\?/g, '.') + '$');
const exeOf = (a) => ((a.exe || a.launch || '').split(/[\\/]/).pop() || '').toLowerCase();

let desks = [], deskId = localStorage.getItem('desk') || 'general';
let autoDesk = localStorage.getItem('autoDesk') !== '0';
let fgExe = null, deckEditing = false, catalog = null, lastAudio = null, lastTele = null, saveTimer = null;
const curDesk = () => desks.find((d) => d.id === deskId) || desks[0];

async function loadDesktops() {
  try {
    desks = (await api('GET', '/api/desktops')).desktops;
    if (!desks.some((d) => d.id === deskId)) deskId = desks[0]?.id;
    renderNav();
    renderDeck();
  } catch {
    setTimeout(loadDesktops, 2000);
  }
}

function saveDesks() {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(async () => {
    try { await api('PUT', '/api/desktops', { desktops: desks }); }  // keep local objects: open editors hold references
    catch (e) { toast(e.message, true); loadDesktops(); }
  }, 250);
}

function setDesk(id, byUser) {
  if (byUser) { autoDesk = false; localStorage.setItem('autoDesk', '0'); }
  if (id === deskId && !byUser) return;
  deskId = id;
  localStorage.setItem('desk', id);
  renderNav();
  renderDeck();
}

function detectDesktop(exe) {
  fgExe = exe;
  if (autoDesk && !deckEditing && exe) {
    const hit = desks.find((d) => (d.links || []).some((l) => globRe(l).test(exe)));
    if (hit && hit.id !== deskId) return setDesk(hit.id, false);
  }
  renderHint();
}

function renderHint() {
  const el = $('deck-eyebrow');
  if (!el) return;
  if (deckEditing) el.textContent = 'Editando';
  else el.textContent = autoDesk ? `Auto · ${fgExe ? fgExe.replace(/\.exe$/, '') : 'detectando'}` : 'Manual';
}

function paintAuto() {
  const c = $('st-auto');
  c.classList.toggle('on', autoDesk);
  c.setAttribute('aria-pressed', autoDesk);
}

function newDesk() {
  const d = { id: uid(), name: 'Nuevo escritorio', icon: 'ph:squares-four', color: ACCENTS[desks.length % ACCENTS.length], links: [], widgets: [] };
  desks.push(d);
  deskId = d.id;
  localStorage.setItem('desk', d.id);
  showView('deck');
  if (!deckEditing) toggleDeckEdit();
  saveDesks(); renderNav(); renderDeck(); openDeskSettings(d, true);
}

// Bottom bar: one slot per desktop, 5 visible, scrolls sideways when there are more.
function renderNav() {
  const track = $('nav-track');
  const slots = desks.map((d) => {
    const b = h('button', 'slot' + (d.id === deskId ? ' active' : ''), `${deckIcon(d.icon)}<span>${esc(d.name)}</span>`);
    b.style.setProperty('--c', cv(d.color || '#34d399'));
    b.dataset.desk = d.id;
    b.setAttribute('aria-label', d.name);
    b.addEventListener('click', () => {
      vibrate(6);
      if (view === 'deck' && deckEditing && d.id === deskId) return openDeskSettings(d);
      setDesk(d.id, true);
      if (view !== 'deck') showView('deck');
    });
    onHold(b, () => openDeskSettings(d));
    return b;
  });
  if (desks.length < 5) {
    const add = h('button', 'slot add', `${ph('plus')}<span>Nuevo</span>`);
    add.setAttribute('aria-label', 'Nuevo escritorio');
    add.addEventListener('click', () => { vibrate(6); newDesk(); });
    slots.push(add);
  }
  track.replaceChildren($('nav-glow'), ...slots);
  renderPager();
  track.style.setProperty('--n', Math.min(5, slots.length));
  paintAuto();
  renderHint();
  requestAnimationFrame(paintNavGlow);
}

// Full-screen pager: thin line segments at the bottom (one per desktop). Tap one, or drag along the line.
function renderPager() {
  const pager = $('pager');
  pager.replaceChildren(...desks.map((d) => {
    const b = h('button', 'pg' + (d.id === deskId ? ' on' : ''), '<i></i>');
    b.style.setProperty('--c', cv(d.color || '#34d399'));
    b.dataset.desk = d.id;
    b.setAttribute('role', 'tab');
    b.setAttribute('aria-selected', d.id === deskId);
    b.setAttribute('aria-label', d.name);
    b.title = d.name;
    return b;
  }));
  pager.hidden = desks.length < 2;
}
function pagerGo(id) {
  if (!id || id === deskId) return;
  const dir = desks.findIndex((d) => d.id === id) > desks.indexOf(curDesk()) ? 1 : -1;
  vibrate(6);
  if (view !== 'deck') showView('deck');
  setDesk(id, true);
  const grid = $('deck-grid');
  grid.classList.remove('swipe-next', 'swipe-prev', 'swipe-edge');
  void grid.offsetWidth;
  grid.classList.add(dir > 0 ? 'swipe-next' : 'swipe-prev');
}
(() => {
  const pager = $('pager');
  let pid = null;
  const at = (e) => document.elementFromPoint(e.clientX, pager.getBoundingClientRect().top + pager.offsetHeight / 2)?.closest('.pg')?.dataset.desk;
  pager.addEventListener('pointerdown', (e) => { pid = e.pointerId; pager.setPointerCapture(pid); pager.classList.add('scrub'); pagerGo(at(e)); });
  pager.addEventListener('pointermove', (e) => { if (e.pointerId === pid) pagerGo(at(e)); });
  const end = (e) => { if (e.pointerId === pid) { pid = null; pager.classList.remove('scrub'); } };
  pager.addEventListener('pointerup', end);
  pager.addEventListener('pointercancel', end);
})();

function paintNavGlow() {
  const track = $('nav-track'), glow = $('nav-glow');
  const on = view === 'deck' && track.querySelector('.slot.active');
  track.querySelectorAll('.slot').forEach((s) => s.classList.toggle('dim', view !== 'deck'));
  glow.style.opacity = on ? 1 : 0;
  if (!on) return;
  glow.style.setProperty('--c', on.style.getPropertyValue('--c'));
  if (navVertical()) {  // landscape: rail on the left
    glow.style.width = '';
    glow.style.height = on.offsetHeight + 'px';
    glow.style.transform = `translateY(${on.offsetTop}px)`;
    const top = on.offsetTop - (track.clientHeight - on.offsetHeight) / 2;
    if (track.scrollHeight > track.clientHeight) track.scrollTo({ top, behavior: 'smooth' });
  } else {
    glow.style.height = '';
    glow.style.width = on.offsetWidth + 'px';
    glow.style.transform = `translateX(${on.offsetLeft}px)`;
    const left = on.offsetLeft - (track.clientWidth - on.offsetWidth) / 2;
    if (track.scrollWidth > track.clientWidth) track.scrollTo({ left, behavior: 'smooth' });
  }
}
const landscapeMq = matchMedia('(orientation: landscape) and (max-height: 520px)');
const navVertical = () => landscapeMq.matches;
window.addEventListener('resize', () => requestAnimationFrame(paintNavGlow));
landscapeMq.addEventListener('change', () => requestAnimationFrame(() => { paintNavGlow(); if (view === 'fps') drawSpark(); }));
// The installed app may still carry the old "portrait" manifest until Chrome refreshes it: ask for free rotation.
if (matchMedia('(display-mode: fullscreen), (display-mode: standalone)').matches) screen.orientation?.lock?.('any').catch(() => {});

function toggleDeckEdit() {
  deckEditing = !deckEditing;
  vibrate();
  $('btn-deck-edit').hidden = !deckEditing;  // outside edit mode: long-press (phone) / right-click (PC) a widget
  renderDeck();
  if (!deckEditing) detectDesktop(fgExe);
}
$('btn-deck-edit').addEventListener('click', toggleDeckEdit);

// Swipe left/right on the desktop = next/previous desktop (no wrap; a small bounce at the ends).
(() => {
  const area = $('view-deck');
  let x0 = 0, y0 = 0, t0 = 0, ok = false;
  area.addEventListener('touchstart', (e) => {
    ok = e.touches.length === 1 && !sheetOpen && !e.target.closest('input, .nav-track');
    if (!ok) return;
    x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; t0 = Date.now();
  }, { passive: true });
  area.addEventListener('touchend', (e) => {
    if (!ok) return;
    ok = false;
    if (deckDrag || Date.now() - deckDragAt < 600) return;
    const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
    if (Math.abs(dx) < 60 || Math.abs(dx) < Math.abs(dy) * 1.6 || Date.now() - t0 > 700) return;
    swipeDesk(dx < 0 ? 1 : -1);
  }, { passive: true });
})();

function swipeDesk(dir) {
  const grid = $('deck-grid');
  const i = desks.indexOf(curDesk()), j = i + dir;
  grid.classList.remove('swipe-next', 'swipe-prev', 'swipe-edge');
  void grid.offsetWidth;  // restart the animation
  if (j < 0 || j >= desks.length) { vibrate([8, 30, 8]); grid.classList.add('swipe-edge'); grid.style.setProperty('--dir', dir); return; }
  vibrate(8);
  setDesk(desks[j].id, true);
  grid.classList.add(dir > 0 ? 'swipe-next' : 'swipe-prev');
}

$('st-auto').addEventListener('click', () => {
  vibrate();
  autoDesk = !autoDesk;
  localStorage.setItem('autoDesk', autoDesk ? '1' : '0');
  toast(autoDesk ? 'Auto: el escritorio sigue al programa al frente' : 'Auto desactivado');
  paintAuto();
  detectDesktop(fgExe);
});

/* ---------- Hold and drag: move a box anywhere on the desktop ----------
   Hold ~0.4 s → the box lifts. Move → it follows the finger and the others make room (FLIP).
   Hold and release without moving (or right-click) → opens the editor, as before. */
let deckDrag = null, deckDragAt = 0;
function holdDrag(el, w, d) {
  const grid = $('deck-grid');
  el.dataset.w = w.id;
  let t = null, x0 = 0, y0 = 0, pid = null, armed = false, moved = false, fired = 0, gx = 0, gy = 0, lastSwap = 0, lastTarget = null;
  const cancelHold = () => { clearTimeout(t); t = null; el.classList.remove('holding'); };
  const layoutPos = () => { const g = grid.getBoundingClientRect(); return { x: g.left + el.offsetLeft, y: g.top + el.offsetTop }; };
  const follow = (cx, cy) => { const p = layoutPos(); el.style.transform = `translate(${cx - gx - p.x}px, ${cy - gy - p.y}px) scale(1.045)`; };
  const swapWith = (target) => {
    const list = d.widgets, from = list.indexOf(w), to = list.indexOf(target._w);
    if (from < 0 || to < 0) return;
    const others = [...grid.children].filter((n) => n !== el);
    const before = new Map(others.map((n) => [n, n.getBoundingClientRect()]));
    list.splice(from, 1); list.splice(to, 0, w);
    grid.insertBefore(el, from < to ? target.nextSibling : target);
    others.forEach((n) => {   // FLIP: everyone else glides to the new place
      const a = before.get(n), b = n.getBoundingClientRect();
      const dx = a.left - b.left, dy = a.top - b.top;
      if (!dx && !dy) return;
      n.style.transition = 'none';
      n.style.transform = `translate(${dx}px, ${dy}px)`;
      requestAnimationFrame(() => { n.style.transition = 'transform 380ms var(--spring)'; n.style.transform = ''; });
      setTimeout(() => { n.style.transition = ''; }, 420);
    });
    lastSwap = Date.now(); vibrate(6);
  };
  el.addEventListener('pointerdown', (e) => {
    if (e.button > 0 || deckDrag || e.target.closest('input, .fader, .mute, .mm-mute, .wx-strip')) return;
    x0 = e.clientX; y0 = e.clientY; pid = e.pointerId; armed = moved = false;
    el.classList.add('holding');
    t = setTimeout(() => {
      t = null; armed = true; deckDrag = el;
      grid.querySelectorAll('.rv').forEach((n) => n.classList.remove('rv'));  // finished intro animations would pin transforms
      el.classList.remove('holding');
      el.style.transition = 'none'; el.style.transform = '';
      const r = el.getBoundingClientRect();
      gx = x0 - r.left; gy = y0 - r.top;
      el.style.transition = '';
      el.classList.add('lifted');
      document.body.classList.add('deck-dragging');
      follow(x0, y0);
      vibrate(18);
      try { el.setPointerCapture(pid); } catch { /* pointer already gone */ }
    }, 420);
  });
  el.addEventListener('pointermove', (e) => {
    if (e.pointerId !== pid) return;
    const dist = Math.hypot(e.clientX - x0, e.clientY - y0);
    if (t && dist > 10) { cancelHold(); return; }
    if (!armed || (!moved && dist < 6)) return;
    moved = true;
    el.classList.add('dragging');
    follow(e.clientX, e.clientY);
    if (e.clientY > innerHeight - 70) scrollBy(0, 10); else if (e.clientY < 90) scrollBy(0, -10);
    const over = document.elementsFromPoint(e.clientX, e.clientY).map((n) => n.closest('#deck-grid > [data-w]')).find((n) => n && n !== el);
    if (!over) { lastTarget = null; return; }
    if (over === lastTarget || Date.now() - lastSwap < 260) return;
    lastTarget = over;
    swapWith(over);
    follow(e.clientX, e.clientY);
  });
  // once lifted, the finger moves the box instead of scrolling the page
  el.addEventListener('touchmove', (e) => { if (armed) e.preventDefault(); }, { passive: false });
  const end = (e) => {
    if (e.pointerId !== pid) return;
    cancelHold();
    if (!armed) return;
    armed = false; fired = Date.now(); deckDrag = null; deckDragAt = Date.now();
    document.body.classList.remove('deck-dragging');
    el.classList.remove('dragging', 'lifted');
    el.classList.add('settling');
    el.style.transform = '';
    setTimeout(() => el.classList.remove('settling'), 420);
    if (moved) { saveDesks(); fitDeck(); vibrate(10); } else openWidgetEditor(w, d);
  };
  el.addEventListener('pointerup', end);
  el.addEventListener('pointercancel', end);
  el.addEventListener('contextmenu', (e) => {
    if (e.target.closest('input')) return;
    e.preventDefault();
    cancelHold();
    if (!armed && !deckDrag && Date.now() - fired > 1000) { fired = Date.now(); vibrate(25); openWidgetEditor(w, d); }
  });
  el.addEventListener('click', (e) => { if (Date.now() - fired < 800) { e.preventDefault(); e.stopImmediatePropagation(); } }, true);
}

/* ---------- Fill the screen: rows grow (up to +45 %) and the grid centres in the free space ---------- */
function fitDeck() {
  const g = $('deck-grid');
  requestAnimationFrame(() => {
    const rows = getComputedStyle(g).gridTemplateRows.split(' ').filter(Boolean).length || 1;
    g.style.setProperty('--rows', rows);
  });
}
window.addEventListener('resize', fitDeck);

// Long-press on the phone, right-click with a mouse: runs fn and swallows the click that follows.
function onHold(el, fn) {
  let t = null, x0 = 0, y0 = 0, fired = 0;
  const cancel = () => { clearTimeout(t); t = null; el.classList.remove('holding'); };
  const fire = () => { fired = Date.now(); el.classList.remove('holding'); vibrate(25); fn(); };
  el.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'mouse' || e.target.closest('input, .mm-mute')) return;
    x0 = e.clientX; y0 = e.clientY;
    el.classList.add('holding');
    t = setTimeout(() => { t = null; fire(); }, 480);
  });
  el.addEventListener('pointermove', (e) => { if (t && Math.hypot(e.clientX - x0, e.clientY - y0) > 10) cancel(); });
  ['pointerup', 'pointercancel', 'pointerleave'].forEach((ev) => el.addEventListener(ev, cancel));
  el.addEventListener('contextmenu', (e) => {
    if (e.target.closest('input')) return;
    e.preventDefault();
    cancel();
    if (Date.now() - fired > 1000) fire();  // Android also sends contextmenu after our own long-press
  });
  el.addEventListener('click', (e) => { if (Date.now() - fired < 800) { e.preventDefault(); e.stopImmediatePropagation(); } }, true);
}

// Full-screen photo behind the current desktop (deck view only). Dimmed with the theme's background colour.
function paintDeskBg() {
  const d = curDesk(), el = $('desk-bg');
  const on = view === 'deck' && d && d.bg;
  el.classList.toggle('on', !!on);
  if (!on) return;
  const a = d.bg_dim ?? 0.45;
  const img = `linear-gradient(180deg, color-mix(in srgb, var(--bg) ${Math.round(a * 85)}%, transparent) 0%, color-mix(in srgb, var(--bg) ${Math.round(Math.min(0.95, a + 0.3) * 100)}%, transparent) 100%), url("${apiUrl('/api/library/' + encodeURIComponent(d.bg))}")`;
  const top = el.lastElementChild;
  if (top && top.dataset.img === img) return;
  const layer = h('div', 'desk-bg-layer');
  layer.dataset.img = img;
  layer.style.backgroundImage = img;
  el.append(layer);
  // fade the new photo in over the old one, then drop the old layers
  requestAnimationFrame(() => requestAnimationFrame(() => layer.classList.add('in')));
  setTimeout(() => { while (el.firstElementChild && el.firstElementChild !== layer) el.firstElementChild.remove(); }, 450);
}

let deckIntro = true; // staggered rise only on the first paint of the deck
function renderDeck() {
  const d = curDesk();
  const grid = $('deck-grid');
  grid.classList.toggle('deck-editing', deckEditing);
  if (!d) return;
  $('deck-title').innerHTML = esc(d.name).replace(/^(\S+)(\s.*)$/, (_, a, b) => `${a}<em>${b}</em>`);
  renderHint();
  const nodes = d.widgets.map((w, i) => {
    const el = buildWidget(w, d);
    el._w = w;
    if (deckIntro) { el.classList.add('rv'); el.style.setProperty('--i', i + 1); }
    holdDrag(el, w, d);
    if (deckEditing) {
      el.append(h('span', 'wid-badge', ph('pencil-simple')));
      el.addEventListener('click', (ev) => { ev.preventDefault(); ev.stopPropagation(); vibrate(); openWidgetEditor(w, d); }, true);
    }
    return el;
  });

  if (deckEditing || !d.widgets.length) {
    const add = h('button', 'add-tile span-2' + (deckIntro || deckEditing ? ' rv' : ''), `<span class="well">${ph('plus')}</span><span>Añadir al escritorio</span>`);

    add.style.setProperty('--i', d.widgets.length + 1);
    add.addEventListener('click', () => { vibrate(); openAddWidget(d); });
    nodes.push(add);
    if (deckEditing) {
      const set = h('button', 'add-tile span-2 rv ghost', `<span class="well">${ph('gear-six')}</span><span>Ajustes de «${esc(d.name)}»</span>`);
      set.style.setProperty('--i', d.widgets.length + 2);
      set.addEventListener('click', () => { vibrate(); openDeskSettings(d); });
      nodes.push(set);
    }
  }
  grid.replaceChildren(...nodes);
  fitDeck();
  // early re-renders (server state arriving) keep the intro; after 1.2 s it never replays
  if (nodes.length && deckIntro === true) deckIntro = setTimeout(() => { deckIntro = false; }, 1200);
  paintDeskBg();
  if (lastAudio) updateMiniMixers(lastAudio);
  if (lastTele) updateStats(lastTele);
  paintDeckState();
}
