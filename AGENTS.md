# AV PcDeck

Phone/tablet control panel for a Windows PC. Python server (`server/`, FastAPI + uvicorn) and a PWA in plain JS (`web/`).

- Installing or reconfiguring for a user: follow [INSTALL.md](INSTALL.md), which drives `scripts/setup.py` (in Claude Code the `/setup` skill points to it).
- Run locally: `.venv\Scripts\python.exe run.py` (port from `config/settings.json`, default 8080). Admin is needed for FPS (ETW) and CPU temperature.
- `web/js/*.js` are classic scripts sharing one global scope, loaded in the order of `web/index.html` (`i18n.js` first, `boot.js` last). Load-time calls go in `boot.js`. When adding a file, list it in `web/sw.js` SHELL and bump `CACHE`.
- Text: write UI and server messages in Spanish. Add the English to `web/js/i18n.js` (EN dict, or EN_PATTERNS for strings with values) and to `server/i18n.py` (EN dict; raise `Problem`/`Missing` with templates).
- Shortcut catalog: edit `scripts/build_catalog.py`, then run it to regenerate `config/catalog.es.json` and `config/catalog.en.json`.
- Optional features (`settings.features`: gpu, cpu_temp, fps, obs, weather) must fail soft: missing hardware or a feature turned off shows `--` or hides the UI (`pcHas()` in `web/js/net.js`).
- No personal data in the repo: `config/` user files, `logs/`, `.venv/` and `tools/platform-tools/` are git-ignored.
