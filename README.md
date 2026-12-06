# AV PcDeck

*[English](README.en.md)*

Convierte un teléfono o tablet Android en un panel de control para tu PC con Windows: botones tipo stream deck, mezclador de audio por app, lanzador de programas, FPS y temperaturas, OBS y clima. Funciona por cable USB o por WiFi, sin cuentas ni nube.

## Instalación (con tu asistente de IA)

No hay instalador: lo instala contigo cualquier asistente de IA que pueda usar la terminal en tu PC (Claude Code, Codex, Gemini CLI, Cursor, GitHub Copilot, Windsurf…). Abre el asistente en una carpeta cualquiera y pega este mensaje:

```text
Instala AV PcDeck en este PC con Windows.
1. Si esta carpeta no tiene el proyecto, clona https://github.com/GonzaloVillagra/AV-PcDeck.git y trabaja dentro de AV-PcDeck.
2. Lee INSTALL.md y síguelo paso a paso.
3. Pregúntame antes de descargar o instalar algo y antes de pedir permisos de Administrador.
4. Háblame en español y explícame cada paso en una o dos frases.
```

El asistente revisa el PC (Python, GPU, adb), te pregunta **qué teléfono o tablet usarás** y **para qué**, ajusta el perfil y activa solo lo que necesitas. Para cambiar algo después, pídele que siga `INSTALL.md` otra vez.

**Con Claude Code** hay un atajo: clona el repo, abre Claude Code en la carpeta y escribe `/setup`.

Al abrir la app por primera vez en el teléfono, este se mide solo (pantalla, RAM, núcleos) y te propone un perfil:
- **Rendimiento**: *Ligero* (sin efectos de vidrio ni animaciones, datos cada 1 s), *Equilibrado* (0,5 s) o *Máximo* (0,35 s).
- **Densidad**: *Compacta*, *Normal* o *Grande* (tablets o verlo de lejos).
- **Idioma**: español o inglés.

Se puede cambiar en Menú ⋯ → *Dispositivo*.

### Instalación manual (sin Claude)
```
python scripts/setup.py doctor
python scripts/setup.py venv
python scripts/setup.py configure --lang es --no-obs
scripts\start.ps1
```
`python scripts/setup.py configure --help` lista todas las opciones.

## Requisitos
| Qué | Para qué | Notas |
|---|---|---|
| Windows 10/11 | Todo | El servidor usa audio, teclado y sensores de Windows |
| Python 3.11+ | Servidor | `winget install -e --id Python.Python.3.12` |
| Android con Chrome | La app | También sirve el navegador del PC |
| adb (platform-tools) | Conexión USB | El asistente ofrece descargarlo de Google |
| Driver PawnIO | Temperatura del CPU | Opcional · `winget install -e --id namazso.PawnIO` |
| OBS Studio 28+ | Control de OBS | Opcional · Herramientas → Ajustes del servidor WebSocket |

Todo lo opcional se puede apagar; lo que falte se muestra como `--`.

## Conectar el teléfono
1. En el teléfono: Ajustes → Acerca del teléfono → toca 7 veces *Número de compilación* → Opciones de desarrollador → **Depuración USB**.
2. Conéctalo por cable y acepta el aviso de depuración.
3. En Chrome del teléfono abre `http://localhost:8080`.
4. Menú ⋮ → **Instalar app** para pantalla completa.

**WiFi**: tras abrirla una vez por USB, el teléfono queda vinculado (guarda un código secreto). Sin cable se conecta solo por WiFi en la misma red; al enchufarlo vuelve a USB.

## Qué hace
- **Escritorios** (barra de abajo): tableros de botones editables. Más de 200 atajos listos (Windows, Office, Ableton, Cubase, OBS…), accesos a programas, teclas, texto, multimedia y widgets (mini mixer, métricas del PC, gamer, clima). Con **Auto**, el escritorio cambia según el programa al frente en el PC.
- **Programas**: lanzador; si ya está abierto, lo trae al frente o lo cierra.
- **Mezclador**: volumen por app y general, salida de audio.
- **Rendimiento**: FPS y frametime de la ventana activa, CPU, GPU (AMD o NVIDIA), RAM, red.
- **Temas**: Glass, Cyberpunk y Retro, claro y oscuro.
- **Vista teléfono** en el PC: `http://localhost:8080/phone.html` muestra la app al tamaño real de tus dispositivos.

Editar desde el PC: abre `http://localhost:8080`, clic derecho en un botón para editarlo.

## Sensores
| Dato | Fuente |
|---|---|
| CPU %, RAM, red | Windows (psutil) |
| GPU AMD: temperatura, uso, VRAM, consumo | Driver Adrenalin (ADLX) |
| GPU NVIDIA: temperatura, uso, VRAM, consumo | Driver NVIDIA (NVML) |
| FPS y frametime | Eventos ETW de Windows (DirectX, Vulkan, OpenGL) · requiere Administrador |
| Temperatura del CPU | LibreHardwareMonitorLib (`tools/lhm/`) + PawnIO · requiere Administrador |

El servidor solo lee sensores mientras un teléfono tiene la app abierta, y más lento si no lo estás tocando.

## Archivos
- `config/settings.json`: idioma, puerto, WiFi, funciones activas, OBS. Lo escribe el asistente al instalar.
- `config/desktops.json`, `config/apps.json`, `config/library/`: lo que creas en la app.
- `config/devices.json`: perfiles de tus teléfonos. `logs/avpcdeck.log`: errores.
- Arranque con Windows: `scripts\install-autostart.ps1` · quitar: `scripts\uninstall-autostart.ps1` · reiniciar: `scripts\restart-server.ps1`.

## Seguridad
Por USB (127.0.0.1) se confía en la conexión. Por WiFi solo acepta equipos de la red local **con** el código de vinculación, que solo se entrega por USB, y bloquea a otras páginas web abiertas en el PC. Con WiFi apagado (`"host": "127.0.0.1"`) nada queda expuesto en la red. Para desvincular todos los teléfonos borra `config/pair_token.txt`.

## Contribuir
Python (FastAPI) en `server/`, la app web (JS sin frameworks) en `web/`. Textos: la interfaz se escribe en español y `web/js/i18n.js` / `server/i18n.py` tienen el inglés. Ver [AGENTS.md](AGENTS.md).

## Licencia
MIT, ver [LICENSE](LICENSE). Componentes de terceros: [THIRD-PARTY.md](THIRD-PARTY.md).
