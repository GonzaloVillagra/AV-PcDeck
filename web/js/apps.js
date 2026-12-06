'use strict';
/* Apps: program shortcuts on the PC (launch, focus, close, customize). */

/* ================= Apps ================= */
let appsList = [], running = {}, editing = false;

function appIcon(a, bust = '') {
  const t = a.icon?.type || 'exe';
  if (t === 'ph') return ph(a.icon.value || 'app-window');
  if (t === 'emoji') return `<span class="emo">${esc(a.icon.value || '⭐')}</span>`;
  if (!a.id) return a.exe ? `<img src="${apiUrl('/api/exeicon.png?path=' + encodeURIComponent(a.exe))}" alt="">` : ph('app-window');
  return `<img class="${t === 'image' ? 'full' : ''}" src="${apiUrl(`/api/apps/${a.id}/icon.png?v=${encodeURIComponent(bust || a._v || '')}`)}" alt="" onerror="this.replaceWith(Object.assign(document.createElement('i'),{className:'ph-light ph-app-window'}))">`;
}
function appFace(a, bust) {
  return `<div class="app-face"><div class="app-core" style="--c:${cv(esc(a.accent || '#34d399'))}">${appIcon(a, bust)}</div></div>`;
}

async function loadApps() {
  try {
    const r = await api('GET', '/api/apps');
    const stamp = Date.now();
    appsList = r.apps.map((a) => ({ ...a, _v: stamp }));
    running = r.running || {};
    renderApps();
    if (desks.length && !sheetOpen) renderDeck();
  } catch { /* offline: keep last */ }
}

function renderApps() {
  const grid = $('apps-grid');
  grid.classList.toggle('editing', editing);
  const tiles = appsList.map((a, i) => {
    const el = h('button', 'app rv');
    el.dataset.id = a.id;
    el.style.setProperty('--i', i + 1);
    el.innerHTML = `${appFace(a)}<span class="app-run"></span><span class="app-edit">${ph('pencil-simple')}</span><span class="app-name">${esc(a.name)}</span>`;
    let pressTimer, long = false;
    el.addEventListener('pointerdown', () => { long = false; pressTimer = setTimeout(() => { long = true; vibrate(20); openEditor(a); }, 550); });
    ['pointerup', 'pointerleave', 'pointercancel'].forEach((ev) => el.addEventListener(ev, () => clearTimeout(pressTimer)));
    el.addEventListener('click', () => {
      if (long) return;
      vibrate();
      if (editing) return openEditor(a);
      if (running[a.id]) return openActions(a, el);
      if (send({ t: 'cmd', action: 'app.open', id: a.id })) pending.set(a.id, el);
    });
    return el;
  });
  const add = h('button', 'app add rv');
  add.style.setProperty('--i', appsList.length + 1);
  add.innerHTML = `<div class="app-face"><div class="app-core">${ph('plus')}</div></div><span class="app-name">Añadir</span>`;
  add.addEventListener('click', () => { vibrate(); openPicker(); });
  const nodes = [...tiles, add];
  if (!appsList.length) nodes.push(h('div', 'empty-note', 'Toca <b>Añadir</b> para crear accesos a tus programas.<br>Toca un programa para abrirlo; si ya está abierto, podrás traerlo al frente o cerrarlo.'));
  grid.replaceChildren(...nodes);
  paintRunning();
}
function paintRunning() {
  document.querySelectorAll('#apps-grid .app[data-id]').forEach((el) => el.classList.toggle('running', !!running[el.dataset.id]));
}

$('btn-edit').addEventListener('click', () => {
  editing = !editing;
  vibrate();
  $('btn-edit').classList.toggle('on', editing);
  $('btn-edit').querySelector('b').textContent = editing ? 'Listo' : 'Editar';
  $('btn-edit').querySelector('i').className = 'ph-light ph-' + (editing ? 'check' : 'pencil-simple');
  $('apps-grid').classList.toggle('editing', editing);
});

function openActions(a, tile) {
  openSheet((root) => {
    root.append(h('div', 'sheet-head', `${appFace(a)}<div><div class="sheet-title">${esc(a.name)}</div><div class="sheet-sub">Abierto en el PC</div></div>`));
    const list = h('div', 'actions');
    const cmd = (action, extra = {}) => { if (send({ t: 'cmd', action, id: a.id, ...extra })) pending.set(a.id, tile); closeSheet(); };
    list.append(
      actButton('Traer al frente', 'arrow-square-out', 'go', () => cmd('app.focus')),
      actButton('Abrir otra ventana', 'plus', '', () => cmd('app.open')),
      actButton('Cerrar', 'x', '', () => cmd('app.close')),
      actButton('Forzar cierre', 'power', 'warn', (b) => {
        if (!b.dataset.armed) { b.dataset.armed = 1; b.querySelector('span').textContent = 'Toca otra vez: se pierde lo no guardado'; return; }
        cmd('app.close', { force: true });
      }),
      actButton('Editar acceso', 'pencil-simple', '', () => openEditor(a)),
    );
    root.append(list);
  });
}

/* ---------- Picker (add) ---------- */
let pickerCache = null;
function openPicker() {
  openSheet((root) => {
    root.append(h('div', 'sheet-head', `<div><div class="sheet-title">Añadir programa</div><div class="sheet-sub">Elige uno instalado o uno abierto ahora</div></div>`));
    const search = h('input', 'input');
    search.placeholder = 'Buscar…';
    const seg = h('div', 'seg', '<button class="on" data-k="installed">Instalados</button><button data-k="open">Abiertos ahora</button>');
    const list = h('div', 'pick-list', '<div class="hint-txt">Cargando…</div>');
    const manual = h('button', 'act', `<span>Escribir ruta manual (.exe / .lnk)</span><span class="nub">${ph('link')}</span>`);
    manual.style.marginTop = '12px';
    manual.addEventListener('click', () => openEditor({ name: '', launch: '', exe: '', icon: { type: 'exe' }, accent: ACCENTS[0] }));
    root.append(search, seg, list, manual);
    search.style.marginBottom = '12px';
    let kind = 'installed';
    const paint = () => {
      if (!pickerCache) return;
      const q = search.value.trim().toLowerCase();
      const items = pickerCache[kind].filter((x) => !q || x.name.toLowerCase().includes(q)).slice(0, 150);
      list.replaceChildren(...(items.length ? items.map((x) => {
        const b = h('button', 'pick', `<img loading="lazy" src="${apiUrl('/api/exeicon.png?path=' + encodeURIComponent(x.exe))}" alt=""><span>${esc(x.name)}</span>${ph('plus')}`);
        b.querySelector('img').onerror = function () { this.style.visibility = 'hidden'; };
        b.addEventListener('click', () => { vibrate(); openEditor({ ...x, icon: { type: 'exe' }, accent: ACCENTS[appsList.length % ACCENTS.length] }); });
        return b;
      }) : [h('div', 'hint-txt', 'Sin resultados')]));
    };
    seg.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => {
      kind = b.dataset.k;
      seg.querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
      paint();
    }));
    search.addEventListener('input', paint);
    api('GET', '/api/apps/installed').then((r) => { pickerCache = r; paint(); }).catch((e) => { list.replaceChildren(h('div', 'hint-txt', esc(e.message))); });
  });
}

/* ---------- Editor (customize) ---------- */
const APP_ICON_SUGGESTIONS = ['music-notes', 'piano-keys', 'waveform', 'microphone-stage', 'guitar', 'headphones', 'game-controller', 'film-slate', 'video-camera', 'globe', 'chat-circle', 'discord-logo', 'spotify-logo', 'steam-logo', 'code', 'terminal-window', 'folder', 'paint-brush', 'camera', 'note-pencil', 'calculator', 'gear', 'house', 'rocket'];

function openEditor(src) {
  const isNew = !src.id;
  const d = { ...src, icon: { ...(src.icon || { type: 'exe' }) } };
  const picked = { image: null };  // picture chosen in this editor (PNG data URL), uploaded on save
  openSheet((root) => {
    const head = h('div', 'sheet-head');
    const preview = () => {
      let face = appFace(d, Date.now());
      if (d.icon.type === 'image' && picked.image) face = `<div class="app-face"><div class="app-core"><img class="full" src="${picked.image}" alt=""></div></div>`;
      head.innerHTML = `${face}<div style="min-width:0"><div class="sheet-title">${esc(d.name || 'Nuevo acceso')}</div><div class="sheet-sub" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(d.exe || d.launch || 'Sin ruta')}</div></div>`;
    };
    preview();
    root.append(head);

    const fName = h('label', 'field', '<span>Nombre</span>');
    fName.append(inputEl(d.name, 'Nombre', (v) => { d.name = v; preview(); }));
    root.append(fName);
    if (isNew && !src.launch) root.append(appPathField(d));
    root.append(appIconField(d, src, picked, preview));
    const fAcc = fieldEl('Color');
    fAcc.append(swatchesEl(d.accent || ACCENTS[0], (c) => { d.accent = c; preview(); }));
    root.append(fAcc);
    if (!isNew && appsList.length > 1) {
      const fOrd = fieldEl('Posición');
      fOrd.append(beforeAfterRow((delta) => moveApp(d.id, delta)));
      root.append(fOrd);
    }

    root.append(footEl({
      saveLabel: isNew ? 'Añadir acceso' : 'Guardar',
      deleteLabel: '¿Borrar?',
      onDelete: isNew ? null : async () => {
        try { await api('DELETE', `/api/apps/${d.id}`); closeSheet(); toast('Acceso eliminado'); } catch (e) { toast(e.message, true); }
      },
      onSave: async () => {
        if (!d.launch) return toast('Falta la ruta del programa', true);
        if (d.icon.type === 'image' && !picked.image && src.icon?.type !== 'image') return toast('Elige una imagen', true);
        if (d.icon.type === 'emoji' && !d.icon.value) return toast('Escribe un emoji', true);
        try {
          const { _v, ...body } = d;
          const saved = await api('POST', '/api/apps', body);
          if (picked.image) await api('POST', `/api/apps/${saved.id}/image`, { data: picked.image });
          vibrate(15);
          closeSheet();
          toast(isNew ? `${saved.name} añadido` : 'Guardado');
          loadApps();
        } catch (e) { toast(e.message, true); }
      },
    }));
  });
}

function appPathField(d) {
  const f = h('label', 'field', '<span>Ruta</span>');
  f.append(inputEl('', 'C:\\Ruta\\programa.exe', (v) => {
    d.launch = v.trim().replace(/^"|"$/g, '');
    d.exe = d.launch.toLowerCase().endsWith('.exe') ? d.launch : '';
  }));
  return f;
}

async function moveApp(id, delta) {
  const ids = appsList.map((x) => x.id), i = ids.indexOf(id), j = i + delta;
  if (j < 0 || j >= ids.length) return;
  [ids[i], ids[j]] = [ids[j], ids[i]];
  try { await api('POST', '/api/apps/order', { ids }); toast(delta < 0 ? 'Movido a la izquierda' : 'Movido a la derecha'); } catch (e) { toast(e.message, true); }
}

const APP_ICON_SOURCES = [['exe', 'Programa'], ['ph', 'Línea'], ['emoji', 'Emoji'], ['image', 'Imagen']];

function appIconField(d, src, picked, preview) {
  const f = fieldEl('Icono');
  const panel = h('div');
  const paint = () => panel.replaceChildren(...APP_ICON_PANELS[d.icon.type](d, src, picked, preview));
  f.append(segEl(APP_ICON_SOURCES, d.icon.type, (k) => {
    d.icon = { type: k, value: k === src.icon?.type ? src.icon.value : (k === 'ph' ? 'app-window' : '') };
    preview(); paint();
  }), panel);
  paint();
  return f;
}

// Panel for each icon source: (draft, original, picked image, preview) → elements
const APP_ICON_PANELS = {
  exe: () => [h('div', 'hint-txt', 'Usa el icono original del programa.')],
  emoji: (d, src, picked, preview) => [inputEl(d.icon.value, 'Pega o escribe un emoji 🎹', (v) => { d.icon.value = [...v.trim()].slice(0, 2).join(''); preview(); })],
  ph: (d, src, picked, preview) => phGridEl({
    base: APP_ICON_SUGGESTIONS, current: d.icon.value,
    placeholder: 'Buscar icono (en inglés: music, game, code…)', onPick: (n) => { d.icon.value = n; preview(); },
  }),
  image(d, src, picked, preview) {
    const usePicture = async (file) => {
      try { picked.image = await fileToPng(file); preview(); } catch (err) { toast(err.message, true); }
    };
    const b = h('button', 'act', `<span>${picked.image || src.icon?.type === 'image' ? 'Cambiar imagen' : 'Elegir imagen de la galería'}</span><span class="nub">${ph('image')}</span>`);
    b.addEventListener('click', () => {
      const inp = $('file-in');
      inp.value = '';
      inp.onchange = () => { if (inp.files[0]) usePicture(inp.files[0]); };
      inp.click();
    });
    // From the library: reuse an icon already uploaded (copied into this app's icon on save).
    const lib = libraryGridEl({ kind: 'icon', selected: null, onPick: async (name) => {
      try { usePicture(await (await fetch(libUrl(name))).blob()); } catch (err) { toast(err.message, true); }
    } });
    lib.style.marginTop = '12px';
    return [b, h('div', 'hint-txt', 'Se recorta al centro en cuadrado. O elige una de tu biblioteca:'), lib];
  },
};
