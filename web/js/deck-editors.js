'use strict';
/* Deck editors: add widget, widget editor, desktop settings. */

const DECK_ICON_SUGGESTIONS = ['play', 'pause', 'play-pause', 'record', 'stop', 'skip-forward', 'skip-back', 'repeat', 'metronome', 'microphone', 'headphones', 'waveform', 'piano-keys', 'faders', 'scissors', 'copy', 'floppy-disk', 'arrow-counter-clockwise', 'magnifying-glass', 'terminal-window', 'chat-circle-dots', 'rocket', 'sparkle', 'lightning'];

// Icon for a button or desktop: 'ph:<name>' (line icon), an emoji, or 'img:<library file>'.
function iconPickerEl(value, onPick) {
  const wrap = h('div');
  const isImg = !!value?.startsWith('img:');
  const isEmoji = value && !value.startsWith('ph:') && !isImg;
  const body = h('div');
  const panels = {
    img: () => [
      libraryGridEl({ kind: 'icon', selected: isImg ? value.slice(4) : null, onPick: (name) => onPick('img:' + name) }),
      h('div', 'hint-txt', 'Tus imágenes guardadas. «Subir» añade una nueva a la biblioteca (se recorta en cuadrado).'),
    ],
    emoji: () => {
      const e = inputEl(isEmoji ? value : '', 'Pega o escribe un emoji 🎹');
      // Only real emoji: plain letters typed here used to end up as the icon ("pi").
      e.addEventListener('input', () => { const m = e.value.match(/\p{Extended_Pictographic}(️|‍\p{Extended_Pictographic})*/u); if (m) onPick(m[0]); });
      return [e];
    },
    ph: () => phGridEl({
      base: DECK_ICON_SUGGESTIONS, current: value?.startsWith('ph:') ? value.slice(3) : '',
      placeholder: 'Buscar icono (en inglés: play, record, save…)', onPick: (n) => onPick('ph:' + n),
    }),
  };
  const paint = (mode) => body.replaceChildren(...panels[mode]());
  const start = isImg ? 'img' : isEmoji ? 'emoji' : 'ph';
  wrap.append(segEl([['ph', 'Línea'], ['emoji', 'Emoji'], ['img', 'Imagen']], start, paint), body);
  paint(start);
  return wrap;
}

function moveRow(list, item, after) {
  return beforeAfterRow((delta) => {
    const i = list.indexOf(item), j = i + delta;
    if (j < 0 || j >= list.length) return;
    [list[i], list[j]] = [list[j], list[i]];
    vibrate(); saveDesks(); renderDeck(); if (after) after(); toast(delta < 0 ? 'Movido antes' : 'Movido después');
  });
}

function targetChoices() {
  const opts = [{ name: 'Ventana al frente', target: null }];
  appsList.forEach((a) => { const exe = exeOf(a); if (exe) opts.push({ name: a.name, target: [exe] }); });
  (catalog?.groups || []).forEach((g) => { if (g.match?.length && !opts.some((o) => o.name === g.name)) opts.push({ name: g.name, target: g.match }); });
  return opts;
}

/* ---------- Add widget ---------- */
async function openAddWidget(d) {
  if (!catalog) { try { catalog = await api('GET', '/api/catalog'); } catch (e) { return toast(e.message, true); } }
  const addW = (w, keepOpen) => {
    d.widgets.push(w);
    saveDesks(); renderDeck(); vibrate(15);
    toast(`Añadido: ${w.label || (w.type === 'stats' ? STAT_KINDS[w.kind || 'all'].name : ({ mixer: 'Mixer', app: 'Programa', weather: 'Clima' })[w.type])}`);
    if (!keepOpen) closeSheet();
  };
  openSheet((root) => {
    root.append(h('div', 'sheet-head', `<div><div class="sheet-title">Añadir a «${esc(d.name)}»</div><div class="sheet-sub">Puedes añadir varios seguidos</div></div>`));
    const body = h('div');
    let groupId = (catalog.groups.find((g) => (d.links || []).some((l) => (g.match || []).includes(l))) || catalog.groups[0]).id;
    const paint = (k) => {
      body.replaceChildren();
      if (k === 'catalog') {
        const rail = h('div', 'profile-bar in-sheet');
        const list = h('div', 'pick-list');
        const q = h('input', 'input'); q.placeholder = `Buscar entre ${catalog.groups.reduce((n, g) => n + g.buttons.length, 0)} atajos…`; q.style.marginBottom = '10px';
        q.type = 'search'; q.autocapitalize = 'off'; q.spellcheck = false;
        const norm = (x) => String(x || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
        const drawList = () => {
          const s = norm(q.value.trim());
          rail.classList.toggle('dim', !!s);
          rail.querySelectorAll('.prof').forEach((x) => x.classList.toggle('on', !s && x.dataset.g === groupId));
          const items = s
            ? catalog.groups.flatMap((g) => g.buttons.filter((b) => norm(`${b.label} ${b.hint} ${g.name}`).includes(s)).map((b) => [g, b]))
            : catalog.groups.find((x) => x.id === groupId).buttons.map((b) => [catalog.groups.find((x) => x.id === groupId), b]);
          if (!items.length) return list.replaceChildren(h('div', 'hint-txt', 'Nada con ese nombre. Prueba en «Propio» para crear el tuyo.'));
          list.replaceChildren(...items.slice(0, 80).map(([g, b]) => {
            const row = h('button', 'pick', `<span class="well sm" style="--c:${cv(esc(b.color || g.color))}">${deckIcon(b.icon)}</span><span>${esc(b.label)}<br><small>${s ? esc(g.name) + ' · ' : ''}${esc(b.hint || '')}</small></span>${ph('plus')}`);
            row.addEventListener('click', () => {
              const w = { type: 'button', id: uid(), size: 1, label: b.label, hint: b.hint || '', icon: b.icon, color: b.color || g.color, action: structuredClone(b.action) };
              if (g.match?.length) { w.target = g.match; w.target_name = g.name; }
              addW(w, true);
            });
            return row;
          }));
        };
        catalog.groups.forEach((g) => {
          const c = h('button', 'prof', `${deckIcon(g.icon)}<span>${esc(g.name)}</span>`);
          c.dataset.g = g.id;
          c.style.setProperty('--c', cv(g.color || '#34d399'));
          c.addEventListener('click', () => { groupId = g.id; q.value = ''; drawList(); list.scrollTop = 0; });
          rail.append(c);
        });
        q.addEventListener('input', drawList);
        body.append(q, rail, list);
        drawList();
      }
      if (k === 'apps') {
        if (!appsList.length) { body.append(h('div', 'hint-txt', 'Primero agrega programas en la pestaña <b>Apps</b>.')); return; }
        const list = h('div', 'pick-list');
        list.append(...appsList.map((a) => {
          const row = h('button', 'pick', `<span class="mini-face">${appIcon(a)}</span><span>${esc(a.name)}</span>${ph('plus')}`);
          row.addEventListener('click', () => addW({ type: 'app', id: uid(), size: 1, app: a.id }, true));
          return row;
        }));
        body.append(list);
      }
      if (k === 'widgets') {
        const list = h('div', 'actions');
        list.append(
          actButton('Mini mixer (volumen general y apps)', 'sliders-horizontal', '', () => addW({ type: 'mixer', id: uid(), size: 2, channels: [] })),
          actButton('Monitoreo PC (CPU, RAM, temperatura, red)', 'cpu', '', () => addW({ type: 'stats', kind: 'pc', id: uid(), size: 2 })),
          ...(pcHas('gpu') || pcHas('fps') ? [actButton('Gamer (FPS, VRAM, temperatura, consumo)', 'game-controller', '', () => addW({ type: 'stats', kind: 'game', id: uid(), size: 2 }))] : []),
          ...(pcHas('weather') ? [actButton('Clima (ciudad o ubicación del teléfono)', 'cloud-sun', '', () => openWidgetEditor({ type: 'weather', id: uid(), size: 2, lat: null, lon: null, place: '' }, d, true))] : []),
        );
        body.append(list);
      }
      if (k === 'custom') {
        const list = h('div', 'actions');
        list.append(actButton('Crear botón propio', 'plus', 'go', () => openWidgetEditor({ type: 'button', id: uid(), size: 1, label: '', hint: '', icon: 'ph:lightning', color: d.color, action: { type: 'keys', keys: '' } }, d, true)));
        body.append(list, h('div', 'hint-txt', 'Atajo de teclado, texto a escribir, tecla multimedia o acción de audio.'));
      }
    };
    root.append(segEl([['catalog', 'Atajos'], ['apps', 'Programas'], ['widgets', 'Widgets'], ['custom', 'Propio']], 'catalog', paint), body);
    paint('catalog');
  });
}

/* ---------- Widget editor ---------- */
const WIDGET_TITLES = { button: 'Botón', app: 'Acceso a programa', mixer: 'Mini mixer', stats: 'Métricas', weather: 'Clima' };
const WIDGET_ICONS = { app: 'app-window', mixer: 'sliders-horizontal', stats: 'gauge', weather: 'cloud-sun' };

function openWidgetEditor(src, d, isNew = false) {
  const w = structuredClone(src);
  openSheet((root) => {
    const head = h('div', 'sheet-head');
    const preview = () => {
      const icon = w.type === 'button' ? deckIcon(w.icon) : ph(WIDGET_ICONS[w.type]);
      head.innerHTML = `<span class="well big" style="--c:${cv(esc(w.color || d.color || '#34d399'))}">${icon}</span><div style="min-width:0"><div class="sheet-title">${esc(w.label || (w.type === 'weather' && w.place) || WIDGET_TITLES[w.type])}</div><div class="sheet-sub">${esc(WIDGET_TITLES[w.type])} · ${esc(d.name)}</div></div>`;
    };
    preview();
    root.append(head, ...(WIDGET_FIELDS[w.type]?.(w, preview) || []));
    if (w.type !== 'mixer') root.append(sizeField(w));
    if (!isNew && d.widgets.length > 1) { const fo = fieldEl('Posición'); fo.append(moveRow(d.widgets, src)); root.append(fo); }

    root.append(footEl({
      saveLabel: isNew ? 'Añadir' : 'Guardar',
      onDelete: isNew ? null : () => { d.widgets.splice(d.widgets.indexOf(src), 1); saveDesks(); renderDeck(); closeSheet(); toast('Quitado'); },
      onSave: () => {
        const problem = widgetProblem(w);
        if (problem) return toast(problem, true);
        if (isNew) d.widgets.push(w); else d.widgets[d.widgets.indexOf(src)] = w;
        saveDesks(); renderDeck(); closeSheet(); vibrate(15); toast(isNew ? 'Añadido' : 'Guardado');
      },
    }));
  });
}

// What is still missing before a widget can be saved (null = ready).
function widgetProblem(w) {
  if (w.type === 'button') {
    if (!w.label?.trim()) return 'Ponle un nombre';
    const a = w.action;
    if (a.type === 'keys' && !(Array.isArray(a.keys) ? a.keys.length : a.keys)) return 'Escribe las teclas';
    if (a.type === 'text' && !a.text) return 'Escribe el texto';
  }
  if (w.type === 'app' && !w.app) return 'Elige un programa';
  if (w.type === 'weather' && w.lat == null) return 'Elige una ciudad';
  return null;
}

// Fields specific to each widget type: (widget, preview) → field elements
const WIDGET_FIELDS = { button: buttonFields, app: appFields, mixer: mixerFields, weather: weatherFields, stats: statsFields };

function buttonFields(w, preview) {
  const f1 = fieldEl('Nombre'); f1.append(inputEl(w.label, 'Nombre del botón', (v) => { w.label = v; preview(); }));
  const f2 = fieldEl('Detalle'); f2.append(inputEl(w.hint, 'Detalle (opcional)', (v) => { w.hint = v; }));
  const fi = fieldEl('Icono'); fi.append(iconPickerEl(w.icon, (v) => { w.icon = v; preview(); }));
  const fc = fieldEl('Color'); fc.append(swatchesEl(w.color, (c) => { w.color = c; preview(); }));
  return [f1, f2, ...actionFields(w), fi, fc, bgFieldEl(w, () => {})];
}

const ACTION_TYPES = [['keys', 'Teclas'], ['text', 'Texto'], ['media', 'Media'], ['audio', 'Audio']];

// "Acción" (what the button does) + "Enviar a" (which program gets the keys / text)
function actionFields(w) {
  const a = w.action || (w.action = { type: 'keys', keys: '' });
  const fa = fieldEl('Acción');
  const actBody = h('div');
  const ft = fieldEl('Enviar a');
  const tBody = h('div', 'chips');
  ft.append(tBody, h('div', 'hint-txt', 'Si eliges un programa, se trae al frente antes de enviar. Si no está abierto, no se envía nada.'));
  const paintTarget = () => {
    ft.hidden = !['keys', 'text'].includes(a.type);
    const opts = targetChoices();
    const curKey = (w.target || []).join(',');
    if (curKey && !opts.some((o) => o.target && o.target.join(',') === curKey)) opts.push({ name: w.target_name || curKey, target: w.target });
    tBody.replaceChildren(...opts.map((o) => {
      const on = (o.target ? o.target.join(',') : '') === curKey;
      const c = h('button', 'opt' + (on ? ' on' : ''), esc(o.name));
      c.addEventListener('click', () => {
        if (o.target) { w.target = o.target; w.target_name = o.name; } else { delete w.target; delete w.target_name; }
        paintTarget();
      });
      return c;
    }));
  };
  const paintAct = (t) => {
    if (t !== a.type) { Object.keys(a).forEach((k) => delete a[k]); a.type = t; }
    actBody.replaceChildren(...(ACTION_EDITORS[t]?.(a) || []));
    paintTarget();
  };
  const types = a.type === 'obs' ? [...ACTION_TYPES, ['obs', 'OBS']] : ACTION_TYPES;
  fa.append(segEl(types, a.type, paintAct), actBody);
  paintAct(a.type);
  return [fa, ft];
}

// Editor for each action type: (action) → elements
const ACTION_EDITORS = {
  keys(a) {
    const k = inputEl(Array.isArray(a.keys) ? a.keys.join(', ') : a.keys, 'ctrl+shift+s', (v) => {
      const parts = v.split(',').map((x) => x.trim().toLowerCase()).filter(Boolean);
      a.keys = parts.length > 1 ? parts : (parts[0] || '');
    });
    k.autocapitalize = 'off'; k.spellcheck = false;
    return [k, h('div', 'hint-txt', 'Une teclas con <b>+</b> (ctrl+alt+t). Secuencia: sepárala con coma (esc, esc). Nombres: ctrl, shift, alt, win, enter, esc, space, tab, f1–f24, up, down, left, right, pageup, pagedown, letras y números.')];
  },
  text(a) {
    const tx = inputEl(a.text, '/compact', (v) => { a.text = v; });
    const en = h('button', 'pill-btn' + (a.enter ? ' on' : ''), `<b>Pulsar Enter al final</b><span class="nub">${ph(a.enter ? 'check' : 'minus')}</span>`);
    en.style.marginTop = '10px';
    en.addEventListener('click', () => { a.enter = !a.enter; en.classList.toggle('on', a.enter); en.querySelector('i').className = 'ph-light ph-' + (a.enter ? 'check' : 'minus'); });
    return [tx, en];
  },
  media(a) {
    a.key = a.key || 'play_pause';
    return [segEl([['play_pause', 'Play'], ['prev', 'Ant.'], ['next', 'Sig.'], ['vol_down', 'Vol −'], ['vol_up', 'Vol +']], a.key, (v) => { a.key = v; })];
  },
  audio(a) {
    a.op = a.op || 'output_cycle';
    return [segEl([['output_cycle', 'Salida'], ['mic_mute_toggle', 'Mute mic'], ['master_mute_toggle', 'Mute PC']], a.op, (v) => { a.op = v; })];
  },
  obs: (a) => [h('div', 'hint-txt', `Acción de OBS: ${esc(a.op || '')}${a.scene ? ' · ' + esc(a.scene) : ''}`)],
};

function appFields(w) {
  const fa = fieldEl('Programa');
  const list = h('div', 'chips');
  appsList.forEach((a) => {
    const c = h('button', 'opt' + (a.id === w.app ? ' on' : ''), esc(a.name));
    c.addEventListener('click', () => { w.app = a.id; list.querySelectorAll('.on').forEach((x) => x.classList.remove('on')); c.classList.add('on'); });
    list.append(c);
  });
  fa.append(list);
  return [fa, bgFieldEl(w, () => {})];
}

function mixerFields(w) {
  const fm = fieldEl('Canales');
  const chips = h('div', 'chips');
  const known = lastAudio ? [{ key: 'master', name: 'General' }, ...lastAudio.sessions] : [{ key: 'master', name: 'General' }];
  (w.channels || []).forEach((k) => { if (!known.some((c) => c.key === k)) known.push({ key: k, name: k.replace(/\.exe$/, '') }); });
  const paintChips = () => {
    const autoC = h('button', 'opt' + (!w.channels?.length ? ' on' : ''), 'Automático (activos)');
    autoC.addEventListener('click', () => { w.channels = []; paintChips(); });
    chips.replaceChildren(autoC, ...known.map((c) => {
      const on = (w.channels || []).includes(c.key);
      const b = h('button', 'opt' + (on ? ' on' : ''), esc(c.name));
      b.addEventListener('click', () => {
        w.channels = (w.channels || []).filter((k) => k !== c.key);
        if (!on) w.channels.push(c.key);
        paintChips();
      });
      return b;
    }));
  };
  paintChips();
  fm.append(chips, h('div', 'hint-txt', 'Solo aparecen las apps que ya sonaron. Las que elijas quedan fijas aunque estén calladas.'));
  const fv = fieldEl('Vista');
  fv.append(segEl([['h', 'Horizontal'], ['v', 'Vertical · consola']], w.view === 'v' ? 'v' : 'h', (v) => { if (v === 'v') w.view = 'v'; else delete w.view; }));
  return [fm, fv];
}

function weatherFields(w, preview) {
  const fw = fieldEl('Ciudad');
  const row = h('div', 'row');
  const q = h('input', 'input grow'); q.placeholder = 'Buscar ciudad'; q.value = w.place || '';
  const go = h('button', 'pill-btn', `<b>Buscar</b><span class="nub">${ph('magnifying-glass')}</span>`);
  row.append(q, go);
  const res = h('div', 'pick-list');
  const pick = (lat, lon, place) => { w.lat = lat; w.lon = lon; w.place = place; preview(); res.replaceChildren(h('div', 'hint-txt', `${ph('check')} ${esc(place)} · ${(+lat).toFixed(2)}, ${(+lon).toFixed(2)}`)); };
  const search = async () => {
    const s = q.value.trim();
    if (s.length < 2) return;
    res.replaceChildren(h('div', 'hint-txt', 'Buscando…'));
    try {
      const r = (await api('GET', '/api/geocode?q=' + encodeURIComponent(s))).results;
      if (!r.length) return res.replaceChildren(h('div', 'hint-txt', 'Sin resultados'));
      res.replaceChildren(...r.map((c) => {
        const b = h('button', 'pick', `<span class="well sm" style="--c:#fbbf24">${ph('map-pin')}</span><span>${esc(c.name)}<br><small>${esc(c.region)}</small></span>${ph('plus')}`);
        b.addEventListener('click', () => { q.value = c.name; pick(c.lat, c.lon, c.name); });
        return b;
      }));
    } catch (e) { res.replaceChildren(h('div', 'hint-txt', esc(e.message))); }
  };
  go.addEventListener('click', search);
  q.addEventListener('keydown', (e) => { if (e.key === 'Enter') search(); });
  const geo = h('button', 'pill-btn', `<b>Usar ubicación del teléfono</b><span class="nub">${ph('crosshair')}</span>`);
  geo.style.marginTop = '10px';
  geo.addEventListener('click', () => {
    if (!navigator.geolocation) return toast('Este navegador no da ubicación', true);
    geo.querySelector('b').textContent = 'Obteniendo ubicación…';
    navigator.geolocation.getCurrentPosition(
      (p) => { geo.querySelector('b').textContent = 'Usar ubicación del teléfono'; q.value = 'Mi ubicación'; pick(+p.coords.latitude.toFixed(3), +p.coords.longitude.toFixed(3), 'Mi ubicación'); },
      () => { geo.querySelector('b').textContent = 'Usar ubicación del teléfono'; toast('Permiso de ubicación denegado', true); },
      { timeout: 10000, maximumAge: 3600000 });
  });
  fw.append(row, res, geo);
  if (w.lat != null) pick(w.lat, w.lon, w.place);
  return [fw];
}

function statsFields(w) {
  const fk = fieldEl('Tipo');
  fk.append(segEl([['pc', 'PC'], ['game', 'Gamer'], ['all', 'Mixto']], STAT_KINDS[w.kind] && w.kind !== 'all' ? w.kind : 'all', (v) => { if (v === 'all') delete w.kind; else w.kind = v; }));
  fk.append(h('div', 'hint-txt', 'PC: CPU, RAM, temperatura y red. Gamer: FPS, VRAM, temperatura GPU y consumo. Todo se mide en el PC sin programas extra: la GPU desde su driver (AMD o NVIDIA), los FPS desde Windows.'));
  return [fk];
}

function sizeField(w) {
  const fs = fieldEl('Tamaño');
  if (['button', 'app', 'stats'].includes(w.type)) {
    fs.append(segEl([['1', 'Normal'], ['sq', w.type === 'stats' ? 'Cuadrado · 1 dato' : 'Cuadrado'], ['2', 'Ancho']], w.size === 2 ? '2' : (w.square ? 'sq' : '1'), (v) => {
      w.size = v === '2' ? 2 : 1;
      if (v === 'sq') w.square = true; else delete w.square;
    }));
  } else if (w.type === 'weather') {
    fs.append(segEl([['1', 'Normal'], ['2', 'Ancho'], ['tall', 'Alto · todo']], w.size === 2 ? '2' : (w.tall ? 'tall' : '1'), (v) => {
      w.size = v === '2' ? 2 : 1;
      if (v === 'tall') w.tall = true; else delete w.tall;
    }));
  } else {
    fs.append(segEl([['1', 'Normal'], ['2', 'Ancho']], String(w.size || 1), (v) => { w.size = +v; }));
  }
  return fs;
}

/* ---------- Desktop settings ---------- */
async function openDeskSettings(src, isNew = false) {
  if (!catalog) { try { catalog = await api('GET', '/api/catalog'); } catch { /* offline: only Apps */ } }
  const d = { name: src.name, icon: src.icon, color: src.color, links: [...(src.links || [])], bg: src.bg, bg_dim: src.bg_dim };
  if (!d.bg) { delete d.bg; delete d.bg_dim; }
  openSheet((root) => {
    const head = h('div', 'sheet-head');
    const preview = () => { head.innerHTML = `<span class="well big" style="--c:${cv(esc(d.color))}">${deckIcon(d.icon)}</span><div><div class="sheet-title">${esc(d.name || 'Escritorio')}</div><div class="sheet-sub">${src.widgets.length} elementos</div></div>`; };
    preview();
    root.append(head);
    const name = h('input', 'input'); name.value = d.name; name.placeholder = 'Nombre';
    name.addEventListener('input', () => { d.name = name.value; preview(); });
    const fn = fieldEl('Nombre'); fn.append(name); root.append(fn);

    const fl = fieldEl('Se activa solo con');
    const chips = h('div', 'chips');
    const opts = [];
    appsList.forEach((a) => { const exe = exeOf(a); if (exe && !opts.some((o) => o.pat === exe)) opts.push({ pat: exe, name: a.name }); });
    (catalog?.groups || []).forEach((g) => (g.links || g.match || []).forEach((pat) => {
      if (!opts.some((o) => o.pat === pat)) opts.push({ pat, name: (g.links || g.match).length > 1 ? `${g.name} · ${pat.replace(/\.exe$/, '')}` : g.name });
    }));
    if (fgExe && !opts.some((o) => o.pat === fgExe)) opts.push({ pat: fgExe, name: `${fgExe.replace(/\.exe$/, '')} (al frente)` });
    d.links.forEach((l) => { if (!opts.some((o) => o.pat === l)) opts.push({ pat: l, name: l.replace(/\.exe$/, '') }); });
    const paintLinks = () => {
      chips.replaceChildren(...opts.map((o) => {
        const on = d.links.includes(o.pat);
        const c = h('button', 'opt' + (on ? ' on' : ''), `${on ? ph('check') + ' ' : ''}${esc(o.name)}`);
        c.addEventListener('click', () => { d.links = on ? d.links.filter((l) => l !== o.pat) : [...d.links, o.pat]; paintLinks(); });
        return c;
      }));
      if (!opts.length) chips.append(h('div', 'hint-txt', 'Agrega programas en la pestaña Apps para vincularlos.'));
    };
    paintLinks();
    fl.append(chips, h('div', 'hint-txt', 'Con <b>Auto</b> activo, este escritorio aparece cuando uno de estos programas está al frente en el PC.'));
    root.append(fl);

    const fi = fieldEl('Icono'); fi.append(iconPickerEl(d.icon, (v) => { d.icon = v; preview(); }));
    const fc = fieldEl('Color'); fc.append(swatchesEl(d.color, (c) => { d.color = c; preview(); }));
    const fb = bgFieldEl(d, () => {});
    fb.querySelector('span').textContent = 'Fondo del escritorio';
    root.append(fi, fc, fb);
    if (desks.length > 1) { const fo = fieldEl('Posición en la barra'); fo.append(moveRow(desks, src, renderNav)); root.append(fo); }

    root.append(footEl({
      saveLabel: 'Guardar',
      onDelete: desks.length > 1 ? () => {
        desks.splice(desks.indexOf(src), 1);
        deskId = desks[0].id;
        saveDesks(); renderNav(); renderDeck(); closeSheet(); toast('Escritorio eliminado');
      } : null,
      onSave: () => {
        if (!d.name.trim()) return toast('Ponle un nombre', true);
        Object.assign(src, { name: d.name.trim(), icon: d.icon, color: d.color, links: d.links });
        if (d.bg) { src.bg = d.bg; src.bg_dim = d.bg_dim ?? 0.45; } else { delete src.bg; delete src.bg_dim; }
        saveDesks(); renderNav(); renderDeck(); closeSheet(); toast(isNew ? 'Escritorio creado' : 'Guardado');
      },
    }));
  });
}
