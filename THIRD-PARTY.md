# Third-party components

## Bundled in this repository (`tools/lhm/`)

| Component | License | Source |
|---|---|---|
| LibreHardwareMonitorLib | MPL-2.0 | https://github.com/LibreHardwareMonitor/LibreHardwareMonitor |
| HidSharp | Apache-2.0 | https://www.zer7.com/software/hidsharp |
| BlackSharp.Core, DiskInfoToolkit, RAMSPDToolkit-NDD | Check each project's license before publishing | Dependencies of LibreHardwareMonitorLib |
| System.*, Microsoft.Bcl.* | MIT | .NET runtime libraries (https://github.com/dotnet/runtime) |

These DLLs are unmodified. The MPL-2.0 source for LibreHardwareMonitorLib is available at the link above.

## Installed by `scripts/setup.py venv` (not bundled)

| Package | License |
|---|---|
| fastapi | MIT |
| uvicorn | BSD-3-Clause |
| pycaw | MIT |
| comtypes | MIT |
| psutil | BSD-3-Clause |
| httpx | BSD-3-Clause |
| pythonnet | MIT |
| websockets | BSD-3-Clause |

OBS control speaks the obs-websocket v5 protocol directly (`server/obs.py`); no OBS client library is used.

## Downloaded on request

- Android SDK Platform-Tools (adb), from Google, under the Android SDK terms: https://developer.android.com/studio/releases/platform-tools
- PawnIO driver (`winget install namazso.PawnIO`): https://pawnio.eu

## Loaded by the web app from CDNs

- Phosphor Icons (MIT): https://phosphoricons.com
- Geist, Geist Mono and Press Start 2P fonts (SIL Open Font License 1.1), via Google Fonts

## Weather data

Open-Meteo (https://open-meteo.com), CC BY 4.0: attribution is required when the weather widget is shown.
