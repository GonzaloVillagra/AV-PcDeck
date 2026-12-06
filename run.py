import logging
from logging.handlers import RotatingFileHandler

import uvicorn

from server.config import ROOT, load_settings


def _logging() -> None:
    """Console + logs/avpcdeck.log (the startup task runs with no window: errors end up in the file)."""
    (ROOT / "logs").mkdir(exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(name)s: %(message)s", "%Y-%m-%d %H:%M:%S")
    file = RotatingFileHandler(ROOT / "logs" / "avpcdeck.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    console = logging.StreamHandler()
    for h in (file, console):
        h.setFormatter(fmt)
    logging.basicConfig(level=logging.INFO, handlers=[file, console])
    for noisy in ("httpx", "uvicorn.access", "uvicorn.error"):  # "connection open" spam; errors still logged
        logging.getLogger(noisy).setLevel(logging.WARNING)


if __name__ == "__main__":
    _logging()
    s = load_settings()
    # log_config=None: uvicorn's own messages (e.g. "port already in use") also go to the log file
    uvicorn.run("server.main:app", host=s.get("host", "127.0.0.1"), port=s.get("port", 8080), log_config=None)
