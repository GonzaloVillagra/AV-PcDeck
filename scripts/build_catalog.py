"""Builds config/catalog.es.json and catalog.en.json — the ready-made buttons offered in "Añadir al escritorio".

Each row: (label, hint, icon, action) where action is a key combo string, a list of combos (sequence),
or a dict for non-keyboard actions. Rows are written in Spanish; EN translates labels and hints, and
EN_KEYS swaps the Office shortcuts that differ between Spanish and English Office (Save = Ctrl+G / Ctrl+S).
"""
import json
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "config"
GRAY = "#a8a29e"


def T(text, enter=True):
    return {"type": "text", "text": text, "enter": enter}


def M(key):
    return {"type": "media", "key": key}


def A(op):
    return {"type": "audio", "op": op}


GROUPS = [
    ("general", "Windows", "ph:windows-logo", "#34d399", [], None, [
        ("Música", "Play / pausa", "ph:play-pause", M("play_pause")),
        ("Anterior", "Pista", "ph:skip-back", M("prev")),
        ("Siguiente", "Pista", "ph:skip-forward", M("next")),
        ("Subir volumen", "Multimedia", "ph:speaker-simple-high", M("vol_up")),
        ("Bajar volumen", "Multimedia", "ph:speaker-simple-low", M("vol_down")),
        ("Cambiar salida", "Audio", "ph:headphones", A("output_cycle")),
        ("Mute mic", "Micrófono", "ph:microphone-slash", A("mic_mute_toggle")),
        ("Silenciar PC", "Volumen general", "ph:speaker-simple-x", A("master_mute_toggle")),
        ("Dictado", "Win+H", "ph:microphone", "win+h"),
        ("Recorte", "Win+Shift+S", "ph:selection", "win+shift+s"),
        ("Captura completa", "Impr Pant", "ph:camera", "printscreen"),
        ("Portapapeles", "Win+V", "ph:clipboard-text", "win+v"),
        ("Emojis", "Win+.", "ph:smiley", "win+."),
        ("Escritorio", "Win+D", "ph:desktop", "win+d"),
        ("Cambiar ventana", "Alt+Tab", "ph:cards", "alt+tab"),
        ("Cerrar ventana", "Alt+F4", "ph:x-square", "alt+f4"),
        ("Maximizar", "Win+↑", "ph:arrows-out-simple", "win+up"),
        ("Minimizar", "Win+↓", "ph:arrows-in-simple", "win+down"),
        ("Ventana a la izquierda", "Win+←", "ph:align-left", "win+left"),
        ("Ventana a la derecha", "Win+→", "ph:align-right", "win+right"),
        ("Escritorio virtual siguiente", "Win+Ctrl+→", "ph:caret-double-right", "win+ctrl+right"),
        ("Escritorio virtual anterior", "Win+Ctrl+←", "ph:caret-double-left", "win+ctrl+left"),
        ("Explorador", "Win+E", "ph:folder-open", "win+e"),
        ("Administrador de tareas", "Ctrl+Shift+Esc", "ph:list-checks", "ctrl+shift+esc"),
        ("Configuración", "Win+I", "ph:gear-six", "win+i"),
        ("Game Bar", "Win+G", "ph:game-controller", "win+g"),
        ("Grabar pantalla", "Win+Alt+R · Game Bar", "ph:record", "win+alt+r"),
        ("Bloquear PC", "Win+L", "ph:lock-simple", "win+l"),
        ("Copiar", "Ctrl+C", "ph:copy", "ctrl+c"),
        ("Pegar", "Ctrl+V", "ph:clipboard", "ctrl+v"),
        ("Deshacer", "Ctrl+Z", "ph:arrow-counter-clockwise", "ctrl+z"),
    ]),
    ("ableton", "Ableton", "ph:waveform", "#fbbf24", ["ableton live*.exe"], None, [
        ("Play / Stop", "Espacio", "ph:play-pause", "space"),
        ("Continuar", "Shift+Espacio", "ph:play", "shift+space"),
        ("Grabar", "F9 · Arrangement", "ph:record", "f9"),
        ("Capture MIDI", "Ctrl+Shift+C", "ph:piano-keys", "ctrl+shift+c"),
        ("Session / Arrangement", "Tab", "ph:columns", "tab"),
        ("Clip / Dispositivos", "Shift+Tab", "ph:rows", "shift+tab"),
        ("Mostrar mixer", "Ctrl+Alt+M", "ph:faders", "ctrl+alt+m"),
        ("Mostrar browser", "Ctrl+Alt+B", "ph:sidebar-simple", "ctrl+alt+b"),
        ("Seguir reproducción", "Ctrl+Shift+F", "ph:arrow-line-right", "ctrl+shift+f"),
        ("Loop selección", "Ctrl+L", "ph:repeat", "ctrl+l"),
        ("Pista MIDI", "Ctrl+Shift+T", "ph:plus-circle", "ctrl+shift+t"),
        ("Pista de audio", "Ctrl+T", "ph:plus-circle", "ctrl+t"),
        ("Pista de retorno", "Ctrl+Alt+T", "ph:arrow-bend-down-right", "ctrl+alt+t"),
        ("Clip MIDI vacío", "Ctrl+Shift+M", "ph:music-notes-plus", "ctrl+shift+m"),
        ("Insertar escena", "Ctrl+I", "ph:list-plus", "ctrl+i"),
        ("Agrupar pistas", "Ctrl+G", "ph:folders", "ctrl+g"),
        ("Duplicar", "Ctrl+D", "ph:copy", "ctrl+d"),
        ("Dividir clip", "Ctrl+E", "ph:scissors", "ctrl+e"),
        ("Consolidar", "Ctrl+J", "ph:stack", "ctrl+j"),
        ("Cuantizar", "Ctrl+U", "ph:grid-four", "ctrl+u"),
        ("Renombrar", "Ctrl+R", "ph:textbox", "ctrl+r"),
        ("Modo dibujo", "B", "ph:pencil-simple", "b"),
        ("Modo automatización", "A", "ph:chart-line", "a"),
        ("Zoom a selección", "Z", "ph:magnifying-glass-plus", "z"),
        ("Deshacer zoom", "X", "ph:magnifying-glass-minus", "x"),
        ("Exportar audio", "Ctrl+Shift+R", "ph:export", "ctrl+shift+r"),
        ("Deshacer", "Ctrl+Z", "ph:arrow-counter-clockwise", "ctrl+z"),
        ("Rehacer", "Ctrl+Y", "ph:arrow-clockwise", "ctrl+y"),
        ("Guardar", "Ctrl+S", "ph:floppy-disk", "ctrl+s"),
        ("Guardar como", "Ctrl+Shift+S", "ph:floppy-disk-back", "ctrl+shift+s"),
        ("Preferencias", "Ctrl+,", "ph:gear-six", "ctrl+,"),
    ]),
    ("cubase", "Cubase", "ph:sliders", "#f472b6", ["cubase*.exe"], None, [
        ("Play / Stop", "Espacio", "ph:play-pause", "space"),
        ("Stop", "Num 0", "ph:stop", "numpad0"),
        ("Grabar", "Num *", "ph:record", "multiply"),
        ("Al inicio", "Num .", "ph:skip-back", "decimal"),
        ("Adelantar", "Num +", "ph:fast-forward", "add"),
        ("Retroceder", "Num −", "ph:rewind", "subtract"),
        ("Ciclo", "Num /", "ph:repeat", "divide"),
        ("Metrónomo", "C", "ph:metronome", "c"),
        ("Punch in", "I", "ph:sign-in", "i"),
        ("Punch out", "O", "ph:sign-out", "o"),
        ("Locators a selección", "P", "ph:brackets-square", "p"),
        ("Insertar marcador", "Insert", "ph:map-pin", "insert"),
        ("MixConsole", "F3", "ph:faders", "f3"),
        ("Instrumentos VST", "F11", "ph:piano-keys", "f11"),
        ("MediaBay", "F5", "ph:books", "f5"),
        ("Pool", "Ctrl+P", "ph:archive", "ctrl+p"),
        ("Abrir editor", "Ctrl+E", "ph:note-pencil", "ctrl+e"),
        ("Snap", "J", "ph:magnet", "j"),
        ("Zoom total", "Shift+F", "ph:arrows-out-line-horizontal", "shift+f"),
        ("Herramienta selección", "1", "ph:cursor", "1"),
        ("Herramienta rango", "2", "ph:selection", "2"),
        ("Herramienta cortar", "3", "ph:scissors", "3"),
        ("Herramienta pegamento", "4", "ph:link-simple", "4"),
        ("Herramienta borrar", "5", "ph:eraser", "5"),
        ("Herramienta dibujar", "8", "ph:pencil-simple", "8"),
        ("Dividir en cursor", "Alt+X", "ph:scissors", "alt+x"),
        ("Duplicar", "Ctrl+D", "ph:copy", "ctrl+d"),
        ("Repetir", "Ctrl+K", "ph:copy-simple", "ctrl+k"),
        ("Deshacer", "Ctrl+Z", "ph:arrow-counter-clockwise", "ctrl+z"),
        ("Rehacer", "Ctrl+Shift+Z", "ph:arrow-clockwise", "ctrl+shift+z"),
        ("Guardar", "Ctrl+S", "ph:floppy-disk", "ctrl+s"),
    ]),
    ("word", "Word", "ph:file-doc", "#60a5fa", ["winword.exe"], None, [
        ("Guardar", "Ctrl+G", "ph:floppy-disk", "ctrl+g"),
        ("Guardar como", "F12", "ph:floppy-disk-back", "f12"),
        ("Nuevo documento", "Ctrl+U", "ph:file-plus", "ctrl+u"),
        ("Abrir", "Ctrl+A", "ph:folder-open", "ctrl+a"),
        ("Imprimir", "Ctrl+P", "ph:printer", "ctrl+p"),
        ("Negrita", "Ctrl+N", "ph:text-b", "ctrl+n"),
        ("Cursiva", "Ctrl+K", "ph:text-italic", "ctrl+k"),
        ("Subrayado", "Ctrl+S", "ph:text-underline", "ctrl+s"),
        ("Alinear izquierda", "Ctrl+Q", "ph:text-align-left", "ctrl+q"),
        ("Centrar", "Ctrl+T", "ph:text-align-center", "ctrl+t"),
        ("Alinear derecha", "Ctrl+D", "ph:text-align-right", "ctrl+d"),
        ("Justificar", "Ctrl+J", "ph:text-align-justify", "ctrl+j"),
        ("Título 1", "Ctrl+Alt+1", "ph:text-h-one", "ctrl+alt+1"),
        ("Título 2", "Ctrl+Alt+2", "ph:text-h-two", "ctrl+alt+2"),
        ("Título 3", "Ctrl+Alt+3", "ph:text-h-three", "ctrl+alt+3"),
        ("Viñetas", "Ctrl+Shift+L", "ph:list-bullets", "ctrl+shift+l"),
        ("Copiar formato", "Ctrl+Shift+C", "ph:paint-brush", "ctrl+shift+c"),
        ("Pegar formato", "Ctrl+Shift+V", "ph:paint-roller", "ctrl+shift+v"),
        ("Buscar", "Ctrl+B", "ph:magnifying-glass", "ctrl+b"),
        ("Reemplazar", "Ctrl+L", "ph:swap", "ctrl+l"),
        ("Ir a", "Ctrl+I", "ph:arrow-square-in", "ctrl+i"),
        ("Seleccionar todo", "Ctrl+E", "ph:selection-all", "ctrl+e"),
        ("Salto de página", "Ctrl+Enter", "ph:file-plus", "ctrl+enter"),
        ("Ortografía", "F7", "ph:text-aa", "f7"),
        ("Control de cambios", "Ctrl+Shift+E", "ph:git-diff", "ctrl+shift+e"),
        ("Dictado", "Win+H", "ph:microphone", "win+h"),
        ("Deshacer", "Ctrl+Z", "ph:arrow-counter-clockwise", "ctrl+z"),
        ("Rehacer", "Ctrl+Y", "ph:arrow-clockwise", "ctrl+y"),
    ]),
    ("excel", "Excel", "ph:file-xls", "#34d399", ["excel.exe"], None, [
        ("Guardar", "Ctrl+G", "ph:floppy-disk", "ctrl+g"),
        ("Guardar como", "F12", "ph:floppy-disk-back", "f12"),
        ("Editar celda", "F2", "ph:pencil-simple-line", "f2"),
        ("Formato de celdas", "Ctrl+1", "ph:paint-bucket", "ctrl+1"),
        ("Autosuma", "Alt+=", "ph:sigma", "alt+shift+0"),
        ("Filtro", "Ctrl+Shift+L", "ph:funnel", "ctrl+shift+l"),
        ("Insertar gráfico", "Alt+F1", "ph:chart-bar", "alt+f1"),
        ("Formato moneda", "Ctrl+Shift+$", "ph:currency-dollar", "ctrl+shift+4"),
        ("Formato porcentaje", "Ctrl+Shift+%", "ph:percent", "ctrl+shift+5"),
        ("Rellenar abajo", "Ctrl+J", "ph:arrow-fat-down", "ctrl+j"),
        ("Rellenar a la derecha", "Ctrl+D", "ph:arrow-fat-right", "ctrl+d"),
        ("Negrita", "Ctrl+N", "ph:text-b", "ctrl+n"),
        ("Cursiva", "Ctrl+K", "ph:text-italic", "ctrl+k"),
        ("Subrayado", "Ctrl+S", "ph:text-underline", "ctrl+s"),
        ("Buscar", "Ctrl+B", "ph:magnifying-glass", "ctrl+b"),
        ("Reemplazar", "Ctrl+L", "ph:swap", "ctrl+l"),
        ("Insertar celdas", "Ctrl + (+)", "ph:rows-plus-bottom", "ctrl+add"),
        ("Eliminar celdas", "Ctrl + (−)", "ph:minus-square", "ctrl+subtract"),
        ("Seleccionar columna", "Ctrl+Espacio", "ph:columns", "ctrl+space"),
        ("Seleccionar fila", "Shift+Espacio", "ph:rows", "shift+space"),
        ("Ocultar filas", "Ctrl+9", "ph:eye-slash", "ctrl+9"),
        ("Ir al inicio", "Ctrl+Inicio", "ph:arrow-line-up-left", "ctrl+home"),
        ("Ir a la última celda", "Ctrl+Fin", "ph:arrow-line-down-right", "ctrl+end"),
        ("Hoja anterior", "Ctrl+RePág", "ph:caret-left", "ctrl+pageup"),
        ("Hoja siguiente", "Ctrl+AvPág", "ph:caret-right", "ctrl+pagedown"),
        ("Nueva hoja", "Shift+F11", "ph:plus-square", "shift+f11"),
        ("Recalcular", "F9", "ph:arrows-clockwise", "f9"),
        ("Deshacer", "Ctrl+Z", "ph:arrow-counter-clockwise", "ctrl+z"),
        ("Rehacer", "Ctrl+Y", "ph:arrow-clockwise", "ctrl+y"),
    ]),
    ("antigravity", "Antigravity", "ph:rocket", "#a78bfa", ["antigravity*.exe"], None, [
        ("Chat del agente", "Ctrl+L", "ph:chat-circle-dots", "ctrl+l"),
        ("Nueva conversación", "Ctrl+Shift+L", "ph:chat-circle-text", "ctrl+shift+l"),
        ("Detener agente", "Esc", "ph:stop-circle", "esc"),
        ("Aceptar paso", "Alt+Enter", "ph:check-circle", "alt+enter"),
        ("Rechazar paso", "Alt+Shift+Enter", "ph:x-circle", "alt+shift+enter"),
        ("Comentar selección al agente", "Ctrl+Alt+M", "ph:chat-teardrop-text", "ctrl+alt+m"),
        ("Enviar salida de terminal", "Ctrl+Alt+L", "ph:terminal", "ctrl+alt+l"),
        ("Buscar en conversación", "Ctrl+F", "ph:magnifying-glass", "ctrl+f"),
        ("Comandos", "Ctrl+Shift+P", "ph:command", "ctrl+shift+p"),
        ("Abrir archivo", "Ctrl+P", "ph:file-search", "ctrl+p"),
        ("Ir a línea", "Ctrl+G", "ph:list-numbers", "ctrl+g"),
        ("Terminal", "Ctrl+Ñ", "ph:terminal-window", "ctrl+oem_3"),
        ("Nueva terminal", "Ctrl+Shift+Ñ", "ph:plus-square", "ctrl+shift+oem_3"),
        ("Barra lateral", "Ctrl+B", "ph:sidebar-simple", "ctrl+b"),
        ("Explorador", "Ctrl+Shift+E", "ph:files", "ctrl+shift+e"),
        ("Buscar en todo", "Ctrl+Shift+F", "ph:magnifying-glass", "ctrl+shift+f"),
        ("Control de código", "Ctrl+Shift+G", "ph:git-branch", "ctrl+shift+g"),
        ("Extensiones", "Ctrl+Shift+X", "ph:puzzle-piece", "ctrl+shift+x"),
        ("Ir a definición", "F12", "ph:arrow-square-out", "f12"),
        ("Renombrar símbolo", "F2", "ph:textbox", "f2"),
        ("Formatear documento", "Shift+Alt+F", "ph:magic-wand", "shift+alt+f"),
        ("Mover línea arriba", "Alt+↑", "ph:arrow-up", "alt+up"),
        ("Mover línea abajo", "Alt+↓", "ph:arrow-down", "alt+down"),
        ("Borrar línea", "Ctrl+Shift+K", "ph:backspace", "ctrl+shift+k"),
        ("Depurar", "F5", "ph:bug", "f5"),
        ("Ejecutar sin depurar", "Ctrl+F5", "ph:play", "ctrl+f5"),
        ("Cerrar pestaña", "Ctrl+W", "ph:x", "ctrl+w"),
        ("Reabrir pestaña", "Ctrl+Shift+T", "ph:arrow-counter-clockwise", "ctrl+shift+t"),
        ("Guardar", "Ctrl+S", "ph:floppy-disk", "ctrl+s"),
        ("Guardar todo", "Ctrl+K S", "ph:floppy-disk-back", ["ctrl+k", "s"]),
    ]),
    ("claude", "Claude Code", "ph:sparkle", "#f59e0b",
     ["claude.exe", "windowsterminal.exe", "antigravity*.exe", "code.exe"], ["claude.exe", "windowsterminal.exe"], [
        ("Aceptar / Enviar", "Enter", "ph:arrow-elbow-down-left", "enter"),
        ("Interrumpir", "Esc", "ph:stop-circle", "esc"),
        ("Cambiar modo", "Shift+Tab · plan / auto", "ph:shuffle", "shift+tab"),
        ("Volver atrás", "Esc Esc", "ph:clock-counter-clockwise", ["esc", "esc"]),
        ("Mensaje anterior", "↑", "ph:arrow-up", "up"),
        ("Limpiar pantalla", "Ctrl+L", "ph:eraser", "ctrl+l"),
        ("Opción 1", "Sí", "ph:number-circle-one", "1"),
        ("Opción 2", "Sí, no volver a preguntar", "ph:number-circle-two", "2"),
        ("Opción 3", "No", "ph:number-circle-three", "3"),
        ("Continúa", "Escribe «continúa»", "ph:play-circle", T("continúa")),
        ("/compact", "Resumir contexto", "ph:arrows-in", T("/compact")),
        ("/clear", "Conversación nueva", "ph:broom", T("/clear")),
        ("/model", "Elegir modelo", "ph:cpu", T("/model")),
        ("/resume", "Retomar sesión", "ph:play-circle", T("/resume")),
        ("/context", "Uso del contexto", "ph:chart-pie-slice", T("/context")),
        ("/review", "Revisar cambios", "ph:magnifying-glass", T("/review")),
        ("/init", "Crear CLAUDE.md", "ph:file-plus", T("/init")),
        ("/memory", "Editar memoria", "ph:brain", T("/memory")),
        ("/config", "Ajustes", "ph:gear-six", T("/config")),
        ("/help", "Ayuda", "ph:question", T("/help")),
    ]),
    ("obs", "OBS", "ph:broadcast", "#fb7185", ["obs64.exe"], None, [
        ("Grabar", "Iniciar / detener", "ph:record", {"type": "obs", "op": "record_toggle"}),
        ("Pausar grabación", "OBS", "ph:pause", {"type": "obs", "op": "record_pause_toggle"}),
        ("Transmitir", "Iniciar / detener", "ph:broadcast", {"type": "obs", "op": "stream_toggle"}),
        ("Escena «Estudio»", "Edita el nombre de la escena", "ph:film-slate", {"type": "obs", "op": "scene", "scene": "Estudio"}),
    ]),
]

STOP_COLOR = {"Grabar": "#fb7185", "Interrumpir": "#fb7185", "Detener agente": "#fb7185", "Rechazar paso": "#fb7185",
              "Aceptar paso": "#34d399", "Deshacer": GRAY, "Rehacer": GRAY, "Guardar": GRAY}


EN = {
    "Música": "Music", "Play / pausa": "Play / pause", "Anterior": "Previous", "Pista": "Track", "Siguiente": "Next",
    "Subir volumen": "Volume up", "Multimedia": "Media", "Bajar volumen": "Volume down", "Cambiar salida": "Switch output",
    "Micrófono": "Microphone", "Silenciar PC": "Mute PC", "Volumen general": "Master volume", "Dictado": "Dictation",
    "Recorte": "Snip", "Captura completa": "Full screenshot", "Impr Pant": "PrtScn", "Portapapeles": "Clipboard",
    "Escritorio": "Desktop", "Cambiar ventana": "Switch window", "Cerrar ventana": "Close window", "Maximizar": "Maximize",
    "Minimizar": "Minimize", "Ventana a la izquierda": "Window to the left", "Ventana a la derecha": "Window to the right",
    "Escritorio virtual siguiente": "Next virtual desktop", "Escritorio virtual anterior": "Previous virtual desktop",
    "Explorador": "Explorer", "Administrador de tareas": "Task Manager", "Configuración": "Settings",
    "Grabar pantalla": "Record screen", "Bloquear PC": "Lock PC", "Copiar": "Copy", "Pegar": "Paste", "Deshacer": "Undo",
    "Espacio": "Space", "Continuar": "Continue", "Shift+Espacio": "Shift+Space", "Grabar": "Record",
    "Clip / Dispositivos": "Clip / Devices", "Mostrar mixer": "Show mixer", "Mostrar browser": "Show browser",
    "Seguir reproducción": "Follow playback", "Loop selección": "Loop selection", "Pista MIDI": "MIDI track",
    "Pista de audio": "Audio track", "Pista de retorno": "Return track", "Clip MIDI vacío": "Empty MIDI clip",
    "Insertar escena": "Insert scene", "Agrupar pistas": "Group tracks", "Duplicar": "Duplicate", "Dividir clip": "Split clip",
    "Consolidar": "Consolidate", "Cuantizar": "Quantize", "Renombrar": "Rename", "Modo dibujo": "Draw mode",
    "Modo automatización": "Automation mode", "Zoom a selección": "Zoom to selection", "Deshacer zoom": "Undo zoom",
    "Exportar audio": "Export audio", "Rehacer": "Redo", "Guardar": "Save", "Guardar como": "Save as",
    "Preferencias": "Preferences", "Al inicio": "To start", "Adelantar": "Forward", "Retroceder": "Rewind", "Ciclo": "Cycle",
    "Metrónomo": "Metronome", "Locators a selección": "Locators to selection", "Insertar marcador": "Insert marker",
    "Instrumentos VST": "VST instruments", "Abrir editor": "Open editor", "Zoom total": "Zoom to fit",
    "Herramienta selección": "Select tool", "Herramienta rango": "Range tool", "Herramienta cortar": "Split tool",
    "Herramienta pegamento": "Glue tool", "Herramienta borrar": "Erase tool", "Herramienta dibujar": "Draw tool",
    "Dividir en cursor": "Split at cursor", "Repetir": "Repeat", "Nuevo documento": "New document", "Abrir": "Open",
    "Imprimir": "Print", "Negrita": "Bold", "Cursiva": "Italic", "Subrayado": "Underline", "Alinear izquierda": "Align left",
    "Centrar": "Center", "Alinear derecha": "Align right", "Justificar": "Justify", "Título 1": "Heading 1",
    "Título 2": "Heading 2", "Título 3": "Heading 3", "Viñetas": "Bullets", "Copiar formato": "Copy formatting",
    "Pegar formato": "Paste formatting", "Buscar": "Find", "Reemplazar": "Replace", "Ir a": "Go to",
    "Seleccionar todo": "Select all", "Salto de página": "Page break", "Ortografía": "Spelling",
    "Control de cambios": "Track changes", "Editar celda": "Edit cell", "Formato de celdas": "Format cells",
    "Autosuma": "AutoSum", "Filtro": "Filter", "Insertar gráfico": "Insert chart", "Formato moneda": "Currency format",
    "Formato porcentaje": "Percent format", "Rellenar abajo": "Fill down", "Rellenar a la derecha": "Fill right",
    "Insertar celdas": "Insert cells", "Eliminar celdas": "Delete cells", "Seleccionar columna": "Select column",
    "Ctrl+Espacio": "Ctrl+Space", "Seleccionar fila": "Select row", "Ocultar filas": "Hide rows", "Ir al inicio": "Go to start",
    "Ctrl+Inicio": "Ctrl+Home", "Ir a la última celda": "Go to last cell", "Ctrl+Fin": "Ctrl+End",
    "Hoja anterior": "Previous sheet", "Ctrl+RePág": "Ctrl+PgUp", "Hoja siguiente": "Next sheet", "Ctrl+AvPág": "Ctrl+PgDn",
    "Nueva hoja": "New sheet", "Recalcular": "Recalculate", "Chat del agente": "Agent chat",
    "Nueva conversación": "New conversation", "Detener agente": "Stop agent", "Aceptar paso": "Accept step",
    "Rechazar paso": "Reject step", "Comentar selección al agente": "Send selection to agent",
    "Enviar salida de terminal": "Send terminal output", "Buscar en conversación": "Find in conversation",
    "Comandos": "Commands", "Abrir archivo": "Open file", "Ir a línea": "Go to line", "Ctrl+Ñ": "Ctrl+`",
    "Nueva terminal": "New terminal", "Ctrl+Shift+Ñ": "Ctrl+Shift+`", "Barra lateral": "Sidebar",
    "Buscar en todo": "Search everywhere", "Control de código": "Source control", "Extensiones": "Extensions",
    "Ir a definición": "Go to definition", "Renombrar símbolo": "Rename symbol", "Formatear documento": "Format document",
    "Mover línea arriba": "Move line up", "Mover línea abajo": "Move line down", "Borrar línea": "Delete line",
    "Depurar": "Debug", "Ejecutar sin depurar": "Run without debugging", "Cerrar pestaña": "Close tab",
    "Reabrir pestaña": "Reopen tab", "Guardar todo": "Save all", "Aceptar / Enviar": "Accept / Send",
    "Interrumpir": "Interrupt", "Cambiar modo": "Switch mode", "Volver atrás": "Go back", "Mensaje anterior": "Previous message",
    "Limpiar pantalla": "Clear screen", "Opción 1": "Option 1", "Sí": "Yes", "Opción 2": "Option 2",
    "Sí, no volver a preguntar": "Yes, don't ask again", "Opción 3": "Option 3", "Continúa": "Continue",
    "Escribe «continúa»": "Types “continue”", "continúa": "continue", "Resumir contexto": "Summarize context",
    "Conversación nueva": "New conversation", "Elegir modelo": "Choose model", "Retomar sesión": "Resume session",
    "Uso del contexto": "Context usage", "Revisar cambios": "Review changes", "Crear CLAUDE.md": "Create CLAUDE.md",
    "Editar memoria": "Edit memory", "Ajustes": "Settings", "Ayuda": "Help", "Iniciar / detener": "Start / stop",
    "Pausar grabación": "Pause recording", "Transmitir": "Stream", "Escena «Estudio»": "Scene “Studio”",
    "Edita el nombre de la escena": "Edit the scene name", "Estudio": "Studio",
}

# English Office uses other letters: (group, Spanish label) -> keys
EN_KEYS = {
    ("word", "Guardar"): "ctrl+s", ("word", "Nuevo documento"): "ctrl+n", ("word", "Abrir"): "ctrl+o",
    ("word", "Negrita"): "ctrl+b", ("word", "Cursiva"): "ctrl+i", ("word", "Subrayado"): "ctrl+u",
    ("word", "Alinear izquierda"): "ctrl+l", ("word", "Centrar"): "ctrl+e", ("word", "Alinear derecha"): "ctrl+r",
    ("word", "Buscar"): "ctrl+f", ("word", "Reemplazar"): "ctrl+h", ("word", "Ir a"): "ctrl+g",
    ("word", "Seleccionar todo"): "ctrl+a",
    ("excel", "Guardar"): "ctrl+s", ("excel", "Rellenar abajo"): "ctrl+d", ("excel", "Rellenar a la derecha"): "ctrl+r",
    ("excel", "Negrita"): "ctrl+b", ("excel", "Cursiva"): "ctrl+i", ("excel", "Subrayado"): "ctrl+u",
    ("excel", "Buscar"): "ctrl+f", ("excel", "Reemplazar"): "ctrl+h",
}


def action(a, lang):
    if isinstance(a, dict):
        a = dict(a)
        if lang == "en":
            for k in ("text", "scene"):
                if k in a:
                    a[k] = EN.get(a[k], a[k])
        return a
    return {"type": "keys", "keys": a}


def pretty(keys: str) -> str:
    return "+".join(k.capitalize() for k in keys.split("+"))


def build(lang: str):
    en = lang == "en"
    groups = []
    for gid, name, icon, color, match, links, rows in GROUPS:
        g = {"id": gid, "name": name, "icon": icon, "color": color, "match": match, "buttons": []}
        if links is not None:
            g["links"] = links
        for i, (label, hint, ic, act) in enumerate(rows):
            if en and (gid, label) in EN_KEYS:
                act = hint = EN_KEYS[gid, label]
                hint = pretty(hint)
            b = {"id": f"{gid}.{i}", "label": EN.get(label, label) if en else label,
                 "hint": EN.get(hint, hint) if en else hint, "icon": ic, "action": action(act, lang)}
            if label in STOP_COLOR:
                b["color"] = STOP_COLOR[label]
            g["buttons"].append(b)
        groups.append(g)
    (CONFIG / f"catalog.{lang}.json").write_text(json.dumps({"groups": groups}, ensure_ascii=False, indent=1), encoding="utf-8")
    return groups


if __name__ == "__main__":
    for lang in ("es", "en"):
        gs = build(lang)
        print(lang, ", ".join(f"{g['name']} {len(g['buttons'])}" for g in gs))
