# AV PcDeck

*[Español](README.md)*

Turn an Android phone or tablet into a control panel for your Windows PC: stream-deck buttons, per-app audio mixer, program launcher, FPS and temperatures, OBS and weather. Works over a USB cable or WiFi, with no accounts and no cloud.

## Install (with your AI assistant)

There is no installer: any AI assistant that can use a terminal on your PC (Claude Code, Codex, Gemini CLI, Cursor, GitHub Copilot, Windsurf…) installs it with you. Open the assistant in any folder and paste this message:

```text
Install AV PcDeck on this Windows PC.
1. If this folder does not have the project, clone https://github.com/GonzaloVillagra/AV-PcDeck.git and work inside AV-PcDeck.
2. Read INSTALL.md and follow it step by step.
3. Ask me before downloading or installing anything, and before requesting Administrator rights.
4. Talk to me in English and explain each step in one or two sentences.
```

The assistant checks the PC (Python, GPU, adb), asks **which phone or tablet you will use** and **what for**, tunes the profile and turns on only what you need. To change something later, ask it to follow `INSTALL.md` again.

**With Claude Code** there is a shortcut: clone the repo, open Claude Code in the folder and type `/setup`.

The first time the app opens on the phone, it measures itself (screen, RAM, cores) and proposes a profile:
- **Performance**: *Light* (no glass effects or animations, data every 1 s), *Balanced* (0.5 s) or *Maximum* (0.35 s).
- **Density**: *Compact*, *Normal* or *Large* (tablets, or viewing from afar).
- **Language**: Spanish or English.

Change it any time in Menu ⋯ → *Device*.

### Manual install (without Claude)
```
python scripts/setup.py doctor
python scripts/setup.py venv
python scripts/setup.py configure --lang en --no-obs
scripts\start.ps1
```
`python scripts/setup.py configure --help` lists every option.

## Requirements
| What | For | Notes |
|---|---|---|
| Windows 10/11 | Everything | The server uses Windows audio, input and sensors |
| Python 3.11+ | Server | `winget install -e --id Python.Python.3.12` |
| Android with Chrome | The app | The PC browser works too |
| adb (platform-tools) | USB connection | The assistant offers to download it from Google |
| PawnIO driver | CPU temperature | Optional · `winget install -e --id namazso.PawnIO` |
| OBS Studio 28+ | OBS control | Optional · Tools → WebSocket Server Settings |

Every optional piece can be turned off; anything missing shows as `--`.

## Connect the phone
1. On the phone: Settings → About phone → tap *Build number* 7 times → Developer options → **USB debugging**.
2. Plug it in and accept the debugging prompt.
3. In Chrome on the phone open `http://localhost:8080`.
4. Menu ⋮ → **Install app** for full screen.

**WiFi**: after opening it once over USB, the phone is paired (it keeps a secret code). Unplugged, it connects over WiFi on the same network; plugged in again, it goes back to USB.

## What it does
- **Desktops** (bottom bar): editable button boards. 200+ ready-made shortcuts (Windows, Office, Ableton, Cubase, OBS…), program shortcuts, keys, text, media keys and widgets (mini mixer, PC metrics, gamer, weather). With **Auto**, the desktop follows the program in front on the PC.
- **Programs**: launcher; if it is already open, bring it to the front or close it.
- **Mixer**: per-app and master volume, audio output.
- **Performance**: FPS and frame time of the active window, CPU, GPU (AMD or NVIDIA), RAM, network.
- **Themes**: Glass, Cyberpunk and Retro, light and dark.
- **Phone view** on the PC: `http://localhost:8080/phone.html` shows the app at your devices' real size.

Edit from the PC: open `http://localhost:8080` and right-click a button to edit it.

## Sensors
| Value | Source |
|---|---|
| CPU %, RAM, network | Windows (psutil) |
| AMD GPU: temperature, load, VRAM, power | Adrenalin driver (ADLX) |
| NVIDIA GPU: temperature, load, VRAM, power | NVIDIA driver (NVML) |
| FPS and frame time | Windows ETW events (DirectX, Vulkan, OpenGL) · needs Administrator |
| CPU temperature | LibreHardwareMonitorLib (`tools/lhm/`) + PawnIO · needs Administrator |

The server only reads sensors while a phone has the app open, and slower when you are not touching it.

## Files
- `config/settings.json`: language, port, WiFi, enabled features, OBS. Written by the assistant during install.
- `config/desktops.json`, `config/apps.json`, `config/library/`: what you create in the app.
- `config/devices.json`: your phones' profiles. `logs/avpcdeck.log`: errors.
- Start with Windows: `scripts\install-autostart.ps1` · remove: `scripts\uninstall-autostart.ps1` · restart: `scripts\restart-server.ps1`.

## Security
Over USB (127.0.0.1) the connection is trusted. Over WiFi it only accepts devices on the local network **with** the pairing code, which is only handed out over USB, and it blocks other web pages open on the PC. With WiFi off (`"host": "127.0.0.1"`) nothing is exposed on the network. To unpair every phone, delete `config/pair_token.txt`.

## Contributing
Python (FastAPI) in `server/`, the web app (plain JS, no framework) in `web/`. Text: the UI is written in Spanish, and `web/js/i18n.js` / `server/i18n.py` hold the English. See [AGENTS.md](AGENTS.md).

## License
MIT, see [LICENSE](LICENSE). Third-party components: [THIRD-PARTY.md](THIRD-PARTY.md).
