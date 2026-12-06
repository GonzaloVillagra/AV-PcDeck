"""WiFi access. USB (adb reverse) arrives as 127.0.0.1 and is trusted; anything else must come from a
private LAN address AND carry the pairing token, which the phone only gets while plugged in by USB."""
import ipaddress
import secrets
import socket

from .config import CONFIG_DIR

TOKEN_FILE = CONFIG_DIR / "pair_token.txt"


def _load_token() -> str:
    if TOKEN_FILE.exists():
        t = TOKEN_FILE.read_text(encoding="utf-8").strip()
        if len(t) >= 32:
            return t
    t = secrets.token_urlsafe(32)
    TOKEN_FILE.write_text(t, encoding="utf-8")
    return t


TOKEN = _load_token()


def is_loopback(host: str | None) -> bool:
    try:
        return ipaddress.ip_address(host or "").is_loopback
    except ValueError:
        return False


def is_lan(host: str | None) -> bool:
    """Private IPv4/IPv6 (192.168.x, 10.x, 172.16-31.x, fd00::/8), not link-local or public."""
    try:
        ip = ipaddress.ip_address(host or "")
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_private and not ip.is_loopback and not ip.is_link_local


def token_ok(value: str | None) -> bool:
    return bool(value) and secrets.compare_digest(value, TOKEN)


def lan_ips() -> list[str]:
    """This PC's LAN IPv4 addresses; the interface with the default route first."""
    ips: list[str] = []
    try:  # no packet is sent: UDP connect only picks the outgoing interface
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            ips.append(s.getsockname()[0])
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.append(info[4][0])
    except OSError:
        pass
    return [ip for i, ip in enumerate(ips) if is_lan(ip) and ip not in ips[:i]]
