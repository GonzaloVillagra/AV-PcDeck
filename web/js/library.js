'use strict';
/* Image library: icons and backgrounds kept on the PC for reuse. */

/* ---------- Image library (icons + backgrounds kept for reuse) ---------- */
let libCache = null;
async function loadLibrary(force = false) {
  if (!libCache || force) libCache = (await api('GET', '/api/library')).items;
  return libCache;
}
const libUrl = (name) => apiUrl('/api/library/' + encodeURIComponent(name));

// Pick a file and add it to the library. Icons: 192 px square PNG; backgrounds: 720 px JPEG.
function uploadToLibrary(kind) {
  return new Promise((resolve) => {
    const inp = $('file-in');
    inp.value = '';
    inp.onchange = async () => {
      const file = inp.files[0];
      if (!file) return resolve(null);
      try {
        const data = kind === 'bg' ? await fileToJpeg(file) : await fileToPng(file);
        const item = await api('POST', '/api/library', { data, kind });
        await loadLibrary(true);
        toast('Guardada en la biblioteca');
        resolve(item);
      } catch (e) { toast(e.message, true); resolve(null); }
    };
    inp.click();
  });
}

// Grid of library images of one kind. pick mode: tap selects. manage mode: tap twice to delete.
function libraryGridEl({ kind, selected, onPick, manage = false }) {
  const grid = h('div', 'lib-grid' + (kind === 'bg' ? ' bg' : ''));
  let cur = selected;
  const draw = async () => {
    let items;
    try { items = (await loadLibrary()).filter((i) => i.kind === kind); }
    catch (e) { grid.replaceChildren(h('div', 'hint-txt', esc(e.message))); return; }
    const up = h('button', 'lib-tile lib-up', `${ph('upload-simple')}<span>Subir</span>`);
    up.addEventListener('click', async () => {
      const item = await uploadToLibrary(kind);
      if (!item) return;
      if (!manage && onPick) { cur = item.name; onPick(item.name); }
      draw();
    });
    grid.replaceChildren(up, ...items.map((i) => {
      const t = h('button', 'lib-tile' + (i.name === cur ? ' on' : ''), `<img loading="lazy" src="${libUrl(i.name)}" alt="">${i.used ? `<span class="lib-used">${i.used}</span>` : ''}`);
      t.addEventListener('click', async () => {
        vibrate();
        if (!manage) { cur = i.name; grid.querySelectorAll('.on').forEach((x) => x.classList.remove('on')); t.classList.add('on'); onPick(i.name); return; }
        if (i.used) return toast(`En uso en ${i.used} lugar${i.used > 1 ? 'es' : ''}: cámbialo primero`, true);
        if (!t.classList.contains('armed')) {
          grid.querySelectorAll('.armed').forEach((x) => x.classList.remove('armed'));
          t.classList.add('armed');
          t.insertAdjacentHTML('beforeend', `<span class="lib-del">${ph('trash')}Quitar</span>`);
          return;
        }
        try { await api('DELETE', '/api/library/' + encodeURIComponent(i.name)); await loadLibrary(true); toast('Imagen eliminada'); draw(); }
        catch (e) { toast(e.message, true); }
      });
      return t;
    }));
    if (!items.length) grid.append(h('div', 'hint-txt lib-empty', kind === 'bg' ? 'Aún no hay fondos. Súbelos aquí o desde «Fondo» al editar un botón.' : 'Aún no hay iconos. Súbelos aquí o desde «Icono → Imagen».'));
  };
  draw();
  return grid;
}

function openLibrary() {
  openSheet((root) => {
    root.append(h('div', 'sheet-head', `<span class="well big" style="--c:#a78bfa">${ph('images')}</span><div><div class="sheet-title">Biblioteca</div><div class="sheet-sub">Imágenes guardadas para reutilizar</div></div>`));
    const body = h('div');
    const paint = (k) => body.replaceChildren(libraryGridEl({ kind: k, manage: true }),
      h('div', 'hint-txt', 'El número indica cuántos botones o escritorios la usan. Para borrar una imagen sin uso, tócala dos veces.'));
    root.append(segEl([['icon', 'Iconos'], ['bg', 'Fondos']], 'icon', paint), body);
    loadLibrary(true).then(() => paint('icon')).catch(() => paint('icon'));
  });
}

function bgFieldEl(w, onChange) {
  const f = fieldEl('Fondo');
  const prev = h('div', 'bg-prev');
  const row = h('div', 'row');
  const clear = h('button', 'pill-btn', `<b>Sin fondo</b><span class="nub">${ph('x')}</span>`);
  row.append(clear);
  const dimF = h('div');
  dimF.style.marginTop = '10px';
  const paint = () => {
    prev.hidden = clear.hidden = dimF.hidden = !w.bg;
    if (w.bg) prev.style.backgroundImage = bgCss(w);
    onChange();
  };
  const lib = libraryGridEl({ kind: 'bg', selected: w.bg, onPick: (name) => { w.bg = name; w.bg_dim = w.bg_dim ?? 0.45; paint(); } });
  dimF.append(segEl([['0.2', 'Claro'], ['0.45', 'Medio'], ['0.7', 'Oscuro']], String(w.bg_dim ?? 0.45), (v) => { w.bg_dim = +v; paint(); }),
    h('div', 'hint-txt', 'Oscurece la foto para que el texto se lea bien.'));
  clear.addEventListener('click', () => { delete w.bg; delete w.bg_dim; lib.querySelectorAll('.on').forEach((x) => x.classList.remove('on')); paint(); });
  f.append(prev, lib, dimF, row);
  paint();
  return f;
}
