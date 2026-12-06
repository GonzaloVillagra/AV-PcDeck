"""Server messages in Spanish (the source text) and English.

Messages are written in Spanish in the code. `tr()` looks the Spanish text up in EN; parameters go in
{braces} so the template stays the same in both languages. Unknown text is returned unchanged.
"""
LANGS = ("es", "en")

EN = {
    # programs
    "Programa no encontrado": "Program not found",
    "Falta la ruta del programa": "The program path is missing",
    "No existe: {path}": "Not found: {path}",
    "No estaba abierto": "It was not open",
    "Cerrado a la fuerza": "Force closed",
    "Cerrando…": "Closing…",
    "Sin ventana: usa Forzar cierre": "No window: use Force close",
    "{name} no está abierto": "{name} is not open",
    "El programa": "The program",
    "Abriendo {name}": "Opening {name}",
    "{name} al frente": "{name} brought to front",
    "No se encontró su ventana": "Its window was not found",
    # audio
    "Sonidos del sistema": "System sounds",
    "No hay dispositivos de salida": "No output devices",
    "Salida: {name}": "Output: {name}",
    "Operación de audio desconocida: {op}": "Unknown audio operation: {op}",
    # desktops / buttons
    "Acción desconocida en «{label}»": "Unknown action in “{label}”",
    "«{label}»: {error}": "“{label}”: {error}",
    "Ubicación del clima inválida": "Invalid weather location",
    "Widget desconocido: {type}": "Unknown widget: {type}",
    "Formato inválido": "Invalid format",
    "Tecla desconocida: {key}": "Unknown key: {key}",
    "Tipo de acción desconocido: {type}": "Unknown action type: {type}",
    "Botón no encontrado": "Button not found",
    "Acción desconocida: {action}": "Unknown action: {action}",
    "Escritorio": "Desktop",
    "Inicio": "Home",
    # images
    "Imagen inválida": "Invalid image",
    "Imagen demasiado grande": "Image too large",
    "Tipo inválido": "Invalid type",
    "En uso en {n} lugar(es): cámbialo primero": "Used in {n} place(s): change it first",
    "No existe": "Does not exist",
    "sin icono": "no icon",
    "sin imagen": "no image",
    "ruta no válida": "invalid path",
    # OBS
    "OBS no conectado": "OBS not connected",
    "OBS se desconectó": "OBS disconnected",
    "OBS: {error}": "OBS: {error}",
    "OBS está desactivado": "OBS is turned off",
    "Operación OBS desconocida: {op}": "Unknown OBS operation: {op}",
    # network / access
    "solo red local": "local network only",
    "Teléfono no vinculado: conéctalo una vez por USB": "Phone not paired: connect it once by USB",
    "origin no permitido": "origin not allowed",
    "Solo por USB": "USB only",
    # weather
    "Clima no disponible: {error}": "Weather unavailable: {error}",
    "Búsqueda no disponible: {error}": "Search unavailable: {error}",
    "El clima está desactivado": "Weather is turned off",
}


def pick_lang(value: str | None, default: str) -> str:
    v = (value or "").lower()[:2]
    return v if v in LANGS else default


def tr(template: str, lang: str, **params) -> str:
    text = EN.get(template, template) if lang == "en" else template
    return text.format(**{k: (v.text(lang) if isinstance(v, Problem) else v) for k, v in params.items()}) if params else text


class Problem(ValueError):
    """A user-facing error (HTTP 400): Spanish template + parameters, translated when shown."""

    def __init__(self, template: str, **params):
        self.template, self.params = template, params
        super().__init__(tr(template, "es", **params))

    def text(self, lang: str) -> str:
        return tr(self.template, lang, **self.params)


class Missing(Problem, KeyError):
    """Like Problem, for things that do not exist (HTTP 404)."""

    def __str__(self) -> str:
        return self.args[0]


def message(exc: BaseException, lang: str) -> str:
    """Text of any exception in `lang`: Problem renders itself; other messages are looked up as-is."""
    if isinstance(exc, Problem):
        return exc.text(lang)
    return tr(str(exc).strip("'"), lang) or type(exc).__name__
