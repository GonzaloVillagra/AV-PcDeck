'use strict';
/* UI language. The interface is written in Spanish; for English, a MutationObserver rewrites
   text nodes and aria-label / placeholder / title attributes using the dictionary below.
   Loaded before every other script so the first paint is already translated. */

const LANGS = ['es', 'en'];
const LANG = (() => {
  const saved = localStorage.getItem('lang');
  if (LANGS.includes(saved)) return saved;
  return (navigator.language || 'es').toLowerCase().startsWith('es') ? 'es' : 'en';
})();
document.documentElement.lang = LANG;

function setLang(lang) {
  if (!LANGS.includes(lang)) return;
  localStorage.setItem('lang', lang);
  if (lang !== LANG) location.reload();
}

const EN = {
  // Apps
  'Añadir': 'Add', 'Toca': 'Tap', 'para crear accesos a tus programas.': 'to create shortcuts to your programs.',
  'Toca un programa para abrirlo; si ya está abierto, podrás traerlo al frente o cerrarlo.': 'Tap a program to open it; if it is already open you can bring it to the front or close it.',
  'Listo': 'Done', 'Editar': 'Edit', 'Abierto en el PC': 'Open on the PC', 'Traer al frente': 'Bring to front',
  'Abrir otra ventana': 'Open another window', 'Cerrar': 'Close', 'Forzar cierre': 'Force close',
  'Toca otra vez: se pierde lo no guardado': 'Tap again: unsaved work will be lost', 'Editar acceso': 'Edit shortcut',
  'Añadir programa': 'Add program', 'Elige uno instalado o uno abierto ahora': 'Pick an installed or currently open one',
  'Buscar…': 'Search…', 'Instalados': 'Installed', 'Abiertos ahora': 'Open now', 'Cargando…': 'Loading…',
  'Escribir ruta manual (.exe / .lnk)': 'Type a path manually (.exe / .lnk)', 'Sin resultados': 'No results',
  'Nombre': 'Name', 'Color': 'Color', 'Posición': 'Position', 'Añadir acceso': 'Add shortcut', 'Guardar': 'Save',
  '¿Borrar?': 'Delete?', '¿Quitar?': 'Remove?', 'Acceso eliminado': 'Shortcut deleted', 'Falta la ruta del programa': 'The program path is missing',
  'Elige una imagen': 'Pick an image', 'Escribe un emoji': 'Type an emoji', 'Guardado': 'Saved', 'Ruta': 'Path',
  'Movido a la izquierda': 'Moved left', 'Movido a la derecha': 'Moved right', 'Programa': 'Program', 'Línea': 'Line',
  'Emoji': 'Emoji', 'Imagen': 'Image', 'Icono': 'Icon', 'Usa el icono original del programa.': "Uses the program's own icon.",
  'Pega o escribe un emoji 🎹': 'Paste or type an emoji 🎹', 'Buscar icono (en inglés: music, game, code…)': 'Search icon (music, game, code…)',
  'Se recorta al centro en cuadrado. O elige una de tu biblioteca:': 'It is cropped to a centered square. Or pick one from your library:',
  'Antes': 'Before', 'Después': 'After', 'No se pudo leer la imagen': 'Could not read the image',
  'Ese programa ya no está en Apps': 'That program is no longer in Apps', 'Abrir': 'Open', 'Abierto · traer al frente': 'Open · bring to front',
  // Deck editors
  'Tus imágenes guardadas. «Subir» añade una nueva a la biblioteca (se recorta en cuadrado).': 'Your saved images. “Upload” adds a new one to the library (cropped to a square).',
  'Buscar icono (en inglés: play, record, save…)': 'Search icon (play, record, save…)', 'Movido antes': 'Moved earlier', 'Movido después': 'Moved later',
  'Ventana al frente': 'Window to front', 'Puedes añadir varios seguidos': 'You can add several in a row',
  'Nada con ese nombre. Prueba en «Propio» para crear el tuyo.': 'Nothing with that name. Try “Custom” to create your own.',
  'Primero agrega programas en la pestaña': 'First add programs in the', 'Apps': 'Apps',
  'Mini mixer (volumen general y apps)': 'Mini mixer (master and app volume)', 'Monitoreo PC (CPU, RAM, temperatura, red)': 'PC monitor (CPU, RAM, temperature, network)',
  'Gamer (FPS, VRAM, temperatura, consumo)': 'Gamer (FPS, VRAM, temperature, power)', 'Clima (ciudad o ubicación del teléfono)': 'Weather (city or phone location)',
  'Crear botón propio': 'Create your own button', 'Atajo de teclado, texto a escribir, tecla multimedia o acción de audio.': 'Keyboard shortcut, text to type, media key or audio action.',
  'Atajos': 'Shortcuts', 'Programas': 'Programs', 'Widgets': 'Widgets', 'Propio': 'Custom', 'Botón': 'Button',
  'Acceso a programa': 'Program shortcut', 'Mini mixer': 'Mini mixer', 'Métricas': 'Metrics', 'Clima': 'Weather',
  'Quitado': 'Removed', 'Añadido': 'Added', 'Ponle un nombre': 'Give it a name', 'Escribe las teclas': 'Type the keys',
  'Escribe el texto': 'Type the text', 'Elige un programa': 'Pick a program', 'Elige una ciudad': 'Pick a city',
  'Nombre del botón': 'Button name', 'Detalle': 'Detail', 'Detalle (opcional)': 'Detail (optional)', 'Teclas': 'Keys',
  'Texto': 'Text', 'Media': 'Media', 'Audio': 'Audio', 'Acción': 'Action', 'Enviar a': 'Send to',
  'Si eliges un programa, se trae al frente antes de enviar. Si no está abierto, no se envía nada.': 'If you pick a program, it is brought to the front before sending. If it is not open, nothing is sent.',
  'Une teclas con': 'Join keys with',
  '(ctrl+alt+t). Secuencia: sepárala con coma (esc, esc). Nombres: ctrl, shift, alt, win, enter, esc, space, tab, f1–f24, up, down, left, right, pageup, pagedown, letras y números.': '(ctrl+alt+t). Sequence: separate with commas (esc, esc). Names: ctrl, shift, alt, win, enter, esc, space, tab, f1–f24, up, down, left, right, pageup, pagedown, letters and digits.',
  'Pulsar Enter al final': 'Press Enter at the end', 'Play': 'Play', 'Ant.': 'Prev', 'Sig.': 'Next', 'Vol −': 'Vol −', 'Vol +': 'Vol +',
  'Salida': 'Output', 'Mute mic': 'Mute mic', 'Mute PC': 'Mute PC', 'Acción de OBS:': 'OBS action:', 'Canales': 'Channels',
  'General': 'Master', 'Automático (activos)': 'Automatic (active)',
  'Solo aparecen las apps que ya sonaron. Las que elijas quedan fijas aunque estén calladas.': 'Only apps that have played sound appear. The ones you pick stay even when silent.',
  'Vista': 'View', 'Horizontal': 'Horizontal', 'Vertical · consola': 'Vertical · console', 'Ciudad': 'City',
  'Buscar ciudad': 'Search city', 'Buscar': 'Search', 'Buscando…': 'Searching…', 'Enter': 'Enter',
  'Usar ubicación del teléfono': 'Use phone location', 'Este navegador no da ubicación': 'This browser does not provide location',
  'Obteniendo ubicación…': 'Getting location…', 'Mi ubicación': 'My location', 'Permiso de ubicación denegado': 'Location permission denied',
  'Tipo': 'Type', 'Gamer': 'Gamer', 'Mixto': 'Mixed',
  'PC: CPU, RAM, temperatura y red. Gamer: FPS, VRAM, temperatura GPU y consumo. Todo se mide en el PC sin programas extra: la GPU desde su driver (AMD o NVIDIA), los FPS desde Windows.': 'PC: CPU, RAM, temperature and network. Gamer: FPS, VRAM, GPU temperature and power. Everything is measured on the PC with no extra programs: the GPU from its driver (AMD or NVIDIA), FPS from Windows.',
  'Tamaño': 'Size', 'Normal': 'Normal', 'Cuadrado · 1 dato': 'Square · 1 value', 'Cuadrado': 'Square', 'Ancho': 'Wide', 'Alto · todo': 'Tall · everything',
  'Se activa solo con': 'Switches on by itself with', '(al frente)': '(in front)',
  'Agrega programas en la pestaña Apps para vincularlos.': 'Add programs in the Apps tab to link them.', 'Con': 'With', 'Auto': 'Auto',
  'activo, este escritorio aparece cuando uno de estos programas está al frente en el PC.': 'on, this desktop appears when one of these programs is in front on the PC.',
  'Fondo del escritorio': 'Desktop background', 'Posición en la barra': 'Position in the bar', 'Escritorio eliminado': 'Desktop deleted',
  'Escritorio creado': 'Desktop created', 'Editando': 'Editing', 'Manual': 'Manual', 'Nuevo escritorio': 'New desktop', 'Nuevo': 'New',
  'Auto: el escritorio sigue al programa al frente': 'Auto: the desktop follows the program in front', 'Auto desactivado': 'Auto off',
  'Añadir al escritorio': 'Add to desktop', 'Widget desconocido': 'Unknown widget',
  // Library
  'Guardada en la biblioteca': 'Saved to the library', 'Subir': 'Upload', 'Quitar': 'Remove', 'Imagen eliminada': 'Image deleted',
  'Aún no hay fondos. Súbelos aquí o desde «Fondo» al editar un botón.': 'No backgrounds yet. Upload them here or from “Background” while editing a button.',
  'Aún no hay iconos. Súbelos aquí o desde «Icono → Imagen».': 'No icons yet. Upload them here or from “Icon → Image”.',
  'Biblioteca': 'Library', 'Imágenes guardadas para reutilizar': 'Saved images to reuse',
  'El número indica cuántos botones o escritorios la usan. Para borrar una imagen sin uso, tócala dos veces.': 'The number shows how many buttons or desktops use it. To delete an unused image, tap it twice.',
  'Iconos': 'Icons', 'Fondos': 'Backgrounds', 'Fondo': 'Background', 'Sin fondo': 'No background', 'Claro': 'Light', 'Medio': 'Medium',
  'Oscuro': 'Dark', 'Oscurece la foto para que el texto se lea bien.': 'Darkens the photo so the text stays readable.',
  // Mixer
  'Silenciar': 'Mute', 'Volumen': 'Volume', 'Sonidos del sistema': 'System sounds', 'Ninguna app está reproduciendo audio': 'No app is playing audio',
  'Mixer': 'Mixer', 'Esperando audio…': 'Waiting for audio…', 'Mezclador de audio': 'Audio mixer', 'Windows · Audio': 'Windows · Audio',
  // Connection / shell
  'Buscando PC': 'Looking for PC', 'Offline': 'Offline', 'WiFi': 'WiFi', 'Cable detectado: cambiando a USB': 'Cable detected: switching to USB',
  'Sin conexión con el PC': 'No connection to the PC', 'Sin soporte': 'Not supported', 'Activa': 'On', 'Pantalla': 'Screen',
  'Biblioteca de imágenes': 'Image library', 'Apariencia · temas': 'Appearance · themes', 'Rendimiento · FPS': 'Performance · FPS',
  'Terminar edición': 'Finish editing', 'Vista teléfono (PC)': 'Phone view (PC)', 'Salir de pantalla completa': 'Exit full screen',
  'Pantalla completa': 'Full screen', 'Glass': 'Glass', 'Vidrio sobre negro OLED': 'Glass over OLED black', 'Cyberpunk': 'Cyberpunk',
  'Neón, terminal, solo oscuro': 'Neon, terminal, dark only', 'Retro': 'Retro', 'Arcade de los 90, pixel': '90s arcade, pixel',
  'Cyberpunk es solo oscuro': 'Cyberpunk is dark only', 'Apariencia': 'Appearance', 'Tema y modo claro / oscuro': 'Theme and light / dark mode',
  'Tema': 'Theme', 'Modo': 'Mode', 'Cyberpunk solo existe en oscuro.': 'Cyberpunk only exists in dark mode.',
  'También con el botón de sol / luna de arriba. Se guarda en este teléfono.': 'Also with the sun / moon button at the top. Saved on this phone.',
  'Idioma': 'Language', 'Cambio automático de escritorio': 'Automatic desktop switching', 'Pantalla siempre encendida': 'Keep screen on',
  'Cambiar claro / oscuro': 'Toggle light / dark', 'Ocultar barras': 'Hide bars', 'Menú': 'Menu', 'Escritorios': 'Desktops',
  'Mostrar barras': 'Show bars', 'Stream Deck': 'Stream Deck', 'Volver al escritorio': 'Back to desktop', 'Lanzador': 'Launcher',
  // Telemetry
  'Live': 'Live', 'La ventana activa no está dibujando': 'The active window is not drawing',
  'Captura de FPS no disponible (falta administrador)': 'FPS capture unavailable (needs administrator)', 'Vista Gaming FPS': 'Gaming FPS view',
  'Monitoreo PC': 'PC monitor', 'RED': 'NET', 'CONSUMO': 'POWER', 'TEMP CPU': 'CPU TEMP', 'TEMP GPU': 'GPU TEMP', 'Hotspot': 'Hotspot', 'Esperando datos…': 'Waiting for data…',
  // Weather (WMO codes)
  'Despejado': 'Clear', 'Mayormente despejado': 'Mostly clear', 'Parcialmente nublado': 'Partly cloudy', 'Nublado': 'Overcast',
  'Niebla': 'Fog', 'Llovizna': 'Drizzle', 'Llovizna helada': 'Freezing drizzle', 'Lluvia': 'Rain', 'Lluvia helada': 'Freezing rain',
  'Nieve': 'Snow', 'Chubascos': 'Showers', 'Chubascos de nieve': 'Snow showers', 'Tormenta': 'Thunderstorm', 'Sin datos': 'No data',
  // Device profile (wizard)
  'Este dispositivo': 'This device', 'Dispositivo': 'Device', 'Detectado': 'Detected', 'Pantalla de': 'Screen of',
  'Teléfono': 'Phone', 'Tablet': 'Tablet', 'Escritorio (PC)': 'Desktop (PC)', 'Rendimiento': 'Performance',
  'Ligero': 'Light', 'Equilibrado': 'Balanced', 'Máximo': 'Maximum', 'Densidad': 'Density', 'Compacta': 'Compact', 'Grande': 'Large',
  'Sin efectos de vidrio ni animaciones; datos cada 1 s. Para teléfonos con poca RAM o viejos.': 'No glass effects or animations; data every 1 s. For older phones or phones with little RAM.',
  'Efectos completos; datos cada 0,5 s. Recomendado para la mayoría.': 'Full effects; data every 0.5 s. Recommended for most devices.',
  'Efectos completos; datos cada 0,35 s. Para teléfonos y tablets potentes.': 'Full effects; data every 0.35 s. For powerful phones and tablets.',
  'Más contenido en pantalla, botones más chicos.': 'More content on screen, smaller buttons.', 'Tamaño estándar.': 'Standard size.',
  'Botones y texto más grandes; ideal para tablets o verlo de lejos.': 'Bigger buttons and text; ideal for tablets or viewing from afar.',
  'Usar este perfil': 'Use this profile', 'Perfil guardado': 'Profile saved', 'Configura este dispositivo': 'Set up this device',
  'Lo medimos para ajustar pantalla y recursos. Puedes cambiarlo luego en Menú → Dispositivo.': 'We measured it to tune the screen and resources. You can change it later in Menu → Device.',
  // Phone preview (phone.html)
  'Vista teléfono': 'Phone view', 'App instalada': 'Installed app', 'En Chrome': 'In Chrome', 'Vertical': 'Portrait',
  'Recargar': 'Reload', 'Vista normal': 'Normal view', 'Orientación': 'Orientation', 'Cómo se abre en el teléfono': 'How it opens on the phone',
  'Teléfono genérico': 'Generic phone', 'AV PcDeck en el teléfono': 'AV PcDeck on the phone',
  'Recomendado': 'Recommended', 'núcleos': 'cores', 'Perfil de rendimiento y pantalla': 'Performance and screen profile',
};

// Strings with values inside them.
const EN_PATTERNS = [
  [/^Añadido: (.+)$/s, (m) => `Added: ${m[1]}`],
  [/^Añadir a «(.*)»$/s, (m) => `Add to “${m[1]}”`],
  [/^Ajustes de «(.*)»$/s, (m) => `“${m[1]}” settings`],
  [/^Editar «(.*)»$/s, (m) => `Edit “${m[1]}”`],
  [/^Auto · detectando$/, () => 'Auto · detecting'],
  [/^Telemetría · (.+)$/, (m) => `Telemetry · ${m[1]}`],
  [/^Buscar entre (\d+) atajos…$/, (m) => `Search ${m[1]} shortcuts…`],
  [/^Buscar ciudad \(ej\. (.+)\)$/, (m) => `Search city (e.g. ${m[1]})`],
  [/^(.+) añadido$/s, (m) => `${m[1]} added`],
  [/^En uso en (\d+) lugar(?:es)?: cámbialo primero$/, (m) => `Used in ${m[1]} place${m[1] === '1' ? '' : 's'}: change it first`],
  [/^Sin datos del clima · (.*)$/s, (m) => `No weather data · ${m[1]}`],
  [/^(.*·\s*)Sin temperatura de CPU$/s, (m) => `${m[1]}No CPU temperature`],
  [/^(Botón|Acceso a programa|Mini mixer|Métricas|Clima) · (.*)$/s, (m) => `${t(m[1])} · ${m[2]}`],
  [/^Volumen (.+)$/s, (m) => `Volume ${t(m[1])}`],
  [/^Silenciar (.+)$/s, (m) => `Mute ${t(m[1])}`],
  [/^(\d+) núcleos$/, (m) => `${m[1]} cores`],
  [/^(\d+) escritorios?$/, (m) => `${m[1]} desktop${m[1] === '1' ? '' : 's'}`],
];

// Page headings split in two halves with <em> for the accent colour.
const EN_HEADINGS = { Programas: ['Pro', 'grams'], Mezclador: ['Mi', 'xer'], Rendimiento: ['Perfor', 'mance'] };

function t(s) {
  if (LANG === 'es' || !s) return s;
  if (Object.prototype.hasOwnProperty.call(EN, s)) return EN[s];
  for (const [re, fn] of EN_PATTERNS) {
    const m = s.match(re);
    if (m) return fn(m);
  }
  return s;
}

if (LANG !== 'es') {
  const ATTRS = ['aria-label', 'placeholder', 'title'];
  const trText = (node) => {
    const raw = node.nodeValue;
    const s = raw.trim();
    if (!s || !/[a-záéíóúñ¿¡]/i.test(s)) return;
    const out = t(s);
    if (out !== s) node.nodeValue = raw.replace(s, out);
  };
  const trHeading = (el) => {
    const parts = EN_HEADINGS[el.textContent.trim()];
    if (parts) el.innerHTML = `${parts[0]}<em>${parts[1]}</em>`;
  };
  const trElement = (el) => {
    for (const a of ATTRS) {
      const v = el.getAttribute(a);
      if (v) { const out = t(v); if (out !== v) el.setAttribute(a, out); }
    }
    if (el.matches('h1.title')) trHeading(el);
  };
  const trTree = (root) => {
    if (root.nodeType === Node.TEXT_NODE) return trText(root);
    if (root.nodeType !== Node.ELEMENT_NODE || root.closest('script,style,textarea,[data-no-i18n]')) return;
    trElement(root);
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    for (let n = walk.nextNode(); n; n = walk.nextNode()) {
      if (n.nodeType === Node.TEXT_NODE) trText(n);
      else if (!n.matches('script,style,textarea')) trElement(n);
    }
  };
  // Inputs typed by the user (input.value) are never touched: only text nodes and attributes.
  new MutationObserver((records) => {
    for (const r of records) {
      if (r.type === 'childList') r.addedNodes.forEach(trTree);
      else if (r.type === 'characterData') trText(r.target);
      else if (r.type === 'attributes') trElement(r.target);
    }
  }).observe(document.documentElement, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  document.addEventListener('DOMContentLoaded', () => trTree(document.body));
  if (document.body) trTree(document.body);
}
