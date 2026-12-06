# AV PcDeck: install guide

This guide is for an AI assistant with a terminal (Claude Code, Codex, Gemini CLI, Cursor, Copilot, Windsurf…) installing AV PcDeck for the person at the keyboard. A person can follow it by hand too.

There is no installer: you do it with them, step by step, using `scripts/setup.py` (standard library only; every command prints JSON). Talk to them in their language (Spanish or English; ask if unclear). Keep messages short: one step at a time, say what you just did and what comes next.

Ground rules:
- Never download or install anything (Python, adb, PawnIO) without asking first and naming what and from where.
- Anything that needs Administrator opens a Windows UAC prompt that **the user** approves. Say so before you trigger it.
- If you cannot run commands yourself, give the user each command to paste into PowerShell (in the repo folder) and ask them to paste the output back.
- Reconfiguring is safe: `configure` merges into `config/settings.json`, it never wipes it.

## 0. Get the code

If the current folder is not the repo (no `scripts/setup.py`), clone it and work inside it:
`git clone https://github.com/GonzaloVillagra/AV-PcDeck.git` then `cd AV-PcDeck`. No git → offer `winget install -e --id Git.Git`, or download the ZIP from the GitHub page.

## 1. Check the PC

Run `python scripts/setup.py doctor` (use `py -3` if `python` is missing). Read the JSON:
- `python.ok` false or no Python at all → offer `winget install -e --id Python.Python.3.12` (needs their OK), then reopen the terminal.
- `windows` false → stop: the server is Windows-only (Win32 audio, input and sensors).
- `gpus` → tells you AMD / NVIDIA / other. Other or none → GPU telemetry will show `--`; say so.
- `port.free` false → something already uses the port; offer another (8081…) for step 4.
- `autostart` true or `firewall_rule` true → an earlier AV PcDeck install exists. Ask before replacing it.

## 2. Ask about the device and what it is for

Ask these four questions together, numbered, so the user can answer in one message (use your tool's question/choice UI if it has one):
1. **Language** of the app: Español / English.
2. **Which phone or tablet** (brand + model, e.g. "Moto G9 Power", "Galaxy Tab S7", "Pixel 8").
3. **What they want it for** (multi-select): Stream-deck buttons and shortcuts · Audio mixer · Gaming stats (FPS, GPU) · PC monitoring (CPU temp, RAM) · OBS control · Weather widget.
4. **Connection**: USB cable only (most reliable) · USB + WiFi (WiFi needs one USB connection first to pair).

From the model, use what you know about it to propose a device profile. Say what you assumed in one line; the phone's own setup screen measures the real values and the user confirms there:
- `--device-kind`: phone, or tablet (≥ 7").
- `--device-tier`: `light` for ≤ 3 GB RAM or old/entry chips (e.g. Snapdragon 4xx/6xx before 2020, Helio G35/P22, Android Go); `balanced` for mid-range (4–6 GB); `max` for flagships or recent ≥ 8 GB devices.
- `--device-density`: `large` for tablets, `compact` for small phones (< 6"), else `normal`.
- `--device-name`: the model as they wrote it.
If you do not recognise the model, use `balanced` / `normal` and say the phone will measure itself.

Map their answers to features: gaming → `--gpu --fps`; PC monitoring → `--cpu-temp`; OBS → `--obs` (then ask the OBS WebSocket port, default 4455, and password if they set one; OBS → Tools → WebSocket Server Settings); weather → `--weather`. Turn off what they did not pick (`--no-obs`, `--no-fps`…): fewer features = less work for the PC and the phone.

## 3. Install the Python environment

`python scripts/setup.py venv` (2–5 minutes the first time). If it fails, show the last lines of `log` and fix the cause (no internet, old pip, antivirus).

## 4. Write the configuration

One `configure` call with everything from step 2, for example:

```
python scripts/setup.py configure --lang es --port 8080 --no-wifi --gpu --fps --cpu-temp --no-obs --weather --device-name "Moto G9 Power" --device-kind phone --device-tier light --device-density normal
```

WiFi chosen → add `--wifi`. Never print the OBS password back to the user.

## 5. Optional pieces (ask for each one that applies)

- **USB (adb)**, needed for the cable connection: if `doctor.adb` is null, ask: "May I download Google's Android platform-tools (~15 MB, from dl.google.com) into `tools/`?" Yes → `python scripts/setup.py adb --download`. No → they can install it themselves and pass `--adb-path`.
- **CPU temperature**: needs the PawnIO driver (`doctor.pawnio`). If missing, ask, then `winget install -e --id namazso.PawnIO`. Without it the app just shows no CPU temperature.
- **WiFi**: the Windows firewall needs an inbound rule (Private networks only). Run elevated, telling the user a UAC prompt will appear:
  `Start-Process python -Verb RunAs -Wait -ArgumentList '"scripts\setup.py" firewall --add'` (working directory = repo root). Then check `doctor.firewall_rule`.
- **Start with Windows**: `scripts\install-autostart.ps1` (UAC prompt; scheduled task `AVPcDeck`, runs as Administrator so FPS and CPU temperature work). Undo: `scripts\uninstall-autostart.ps1`.

## 6. Start it and connect the phone

- Start: `scripts\start.ps1` (asks for Administrator, needed for FPS and CPU temperature). Without admin it still runs: `.venv\Scripts\python.exe run.py`.
- Check it answers: `curl http://localhost:<port>/api/config` → shows language and features.
- Tell the user, numbered:
  1. On the phone: Settings → About → tap *Build number* 7 times → Developer options → turn on **USB debugging**.
  2. Plug it in and accept the "Allow USB debugging" prompt on the phone.
  3. Open Chrome on the phone at `http://localhost:<port>` (the server runs `adb reverse` by itself when it sees the phone).
  4. The app opens **Set up this device**: it shows the measured screen, RAM and cores with the profile you proposed; confirm or change it.
  5. Chrome menu ⋮ → **Install app** for full screen.
  - WiFi: after that first USB visit the phone is paired; unplugged, it connects by WiFi on its own (same network).
- On the PC, `http://localhost:<port>/phone.html` previews the app at the phone's real size.

Finish with what now works and the one next thing to do. Logs are in `logs\avpcdeck.log`. To change anything later, ask the assistant to follow `INSTALL.md` again (in Claude Code: `/setup`).
