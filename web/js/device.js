'use strict';
/* Device profile: measured on first open and confirmed by the user. It tunes visual effects,
   size (density) and how often the PC sends telemetry. Saved on the phone and reported to the PC. */

const TIERS = {
  light: { label: 'Ligero', interval: 1000, hint: 'Sin efectos de vidrio ni animaciones; datos cada 1 s. Para teléfonos con poca RAM o viejos.' },
  balanced: { label: 'Equilibrado', interval: 500, hint: 'Efectos completos; datos cada 0,5 s. Recomendado para la mayoría.' },
  max: { label: 'Máximo', interval: 350, hint: 'Efectos completos; datos cada 0,35 s. Para teléfonos y tablets potentes.' },
};
const DENSITIES = {
  compact: { label: 'Compacta', hint: 'Más contenido en pantalla, botones más chicos.' },
  normal: { label: 'Normal', hint: 'Tamaño estándar.' },
  large: { label: 'Grande', hint: 'Botones y texto más grandes; ideal para tablets o verlo de lejos.' },
};
const KINDS = { phone: 'Teléfono', tablet: 'Tablet', desktop: 'Escritorio (PC)' };

let deviceProfile = JSON.parse(localStorage.getItem('deviceProfile') || 'null');

function deviceId() {
  let id = localStorage.getItem('deviceId');
  if (!id) { id = uid() + uid(); localStorage.setItem('deviceId', id); }
  return id;
}

// Model name: Chrome on Android gives it through client hints; otherwise parse the user agent.
async function deviceModel() {
  try {
    const hints = await navigator.userAgentData?.getHighEntropyValues(['model', 'platform']);
    if (hints?.model) return hints.model;
    if (hints?.platform && !/android/i.test(hints.platform)) return hints.platform;
  } catch { /* not available */ }
  const m = navigator.userAgent.match(/Android [\d.]+; (?:[a-z]{2}-[a-z]{2}; )?([^;)]+?)(?: Build|\))/i);
  if (m && m[1] !== 'K') return m[1].trim();
  if (/iPad/.test(navigator.userAgent)) return 'iPad';
  if (/iPhone/.test(navigator.userAgent)) return 'iPhone';
  return '';
}

function measureDevice() {
  const width = Math.min(screen.width, screen.height);   // portrait CSS px
  const height = Math.max(screen.width, screen.height);
  const touch = matchMedia('(pointer: coarse)').matches;
  const kind = !touch ? 'desktop' : width >= 600 ? 'tablet' : 'phone';
  const memory = navigator.deviceMemory || 0;          // GB, Chrome only (rounded, max 8)
  const cores = navigator.hardwareConcurrency || 0;
  const weak = (memory && memory <= 3) || (cores && cores <= 4);
  const strong = memory >= 6 && cores >= 8;
  const tier = weak ? 'light' : strong ? 'max' : 'balanced';
  const density = kind === 'tablet' ? 'large' : width < 360 ? 'compact' : 'normal';
  return { kind, width, height, dpr: Math.round(devicePixelRatio * 100) / 100, memory, cores, tier, density };
}

function applyDeviceProfile() {
  const p = deviceProfile || measureDevice();
  const root = document.documentElement;
  root.dataset.perf = p.tier;
  root.dataset.density = p.density;
  const eyebrow = document.querySelector('#view-fps .eyebrow');
  if (eyebrow) eyebrow.textContent = `Telemetría · ${TIERS[p.tier].interval} ms`;
  sendPrefs();
}

// Tells the PC this phone's language and data rate (sent again on every reconnect).
function sendPrefs() {
  const p = deviceProfile || measureDevice();
  if (ws && ws.readyState === 1) ws.send(JSON.stringify({ action: 'prefs', lang: LANG, interval_ms: TIERS[p.tier].interval }));
  if (deviceProfile && !deviceProfile.synced && ws && ws.readyState === 1) {
    api('POST', '/api/devices', { id: deviceId(), ...deviceProfile })
      .then(() => { deviceProfile.synced = true; localStorage.setItem('deviceProfile', JSON.stringify(deviceProfile)); })
      .catch(() => {});
  }
}

// Guess from the model named during /setup on the PC; the measurement still wins on screen size.
function hintedDevice() {
  const m = measureDevice(), hint = pcConfig?.device_hint || {};
  const pick = (key, table) => (hint[key] in table ? hint[key] : m[key]);
  return { ...m, tier: pick('tier', TIERS), density: pick('density', DENSITIES), kind: pick('kind', KINDS), name: hint.name || '' };
}

// First open on this device: wait for the PC's config (it may carry a hint), or open anyway when offline.
let wizardShown = false;
function maybeOpenDeviceWizard() {
  if (deviceProfile || wizardShown) return;
  wizardShown = true;
  openDeviceWizard();
}

function openDeviceWizard() {
  const detected = hintedDevice();
  const draft = { ...detected, ...(deviceProfile || {}), name: deviceProfile?.name || detected.name };
  openSheet((root) => {
    root.append(h('div', 'sheet-head', `<span class="well big" style="--c:var(--sky)">${ph('device-mobile-speaker')}</span><div><div class="sheet-title">Configura este dispositivo</div><div class="sheet-sub">Perfil de rendimiento y pantalla</div></div>`));
    root.append(h('div', 'hint-txt', 'Lo medimos para ajustar pantalla y recursos. Puedes cambiarlo luego en Menú → Dispositivo.'));

    const facts = h('div', 'device-facts');
    const paintFacts = () => {
      const specs = [`${detected.width} × ${detected.height} px · ×${detected.dpr}`];
      if (detected.memory) specs.push(`${detected.memory} GB RAM`);
      if (detected.cores) specs.push(`${detected.cores} núcleos`);
      facts.replaceChildren(
        h('div', 'df-name', esc(draft.name || KINDS[draft.kind])),
        ...specs.map((s) => h('div', 'df-spec', esc(s))),
      );
    };
    paintFacts();
    deviceModel().then((m) => { if (m && !draft.name) { draft.name = m; paintFacts(); } });

    const choice = (label, table, key, labelOf) => {
      const f = fieldEl(label);
      const hint = h('div', 'hint-txt');
      const paintHint = () => {
        hint.replaceChildren();
        if (table[draft[key]]?.hint) hint.append(table[draft[key]].hint);
        if (draft[key] === detected[key]) hint.append(' ', h('span', 'df-rec', 'Recomendado'));
      };
      f.append(segEl(Object.keys(table).map((k) => [k, labelOf(table[k])]), draft[key], (v) => { draft[key] = v; paintHint(); paintFacts(); }), hint);
      paintHint();
      return f;
    };
    const lang = fieldEl('Idioma');
    let pickedLang = LANG;
    lang.append(segEl([['es', 'Español'], ['en', 'English']], LANG, (v) => { pickedLang = v; }));

    const ok = h('button', 'pill-btn primary grow', `<b>Usar este perfil</b><span class="nub">${ph('check')}</span>`);
    ok.addEventListener('click', () => {
      vibrate();
      const { memory, cores, ...profile } = draft;
      deviceProfile = { ...profile, synced: false };
      localStorage.setItem('deviceProfile', JSON.stringify(deviceProfile));
      applyDeviceProfile();
      closeSheet();
      toast('Perfil guardado');
      if (pickedLang !== LANG) setTimeout(() => setLang(pickedLang), 400);
    });
    const foot = h('div', 'sheet-foot');
    foot.append(ok);
    root.append(
      facts,
      choice('Tipo', Object.fromEntries(Object.entries(KINDS).map(([k, l]) => [k, { label: l }])), 'kind', (x) => x.label),
      choice('Rendimiento', TIERS, 'tier', (x) => x.label),
      choice('Densidad', DENSITIES, 'density', (x) => x.label),
      lang, foot,
    );
  });
}
