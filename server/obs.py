"""OBS Studio through its built-in WebSocket server (obs-websocket v5, OBS 28+). Runs on its own thread.

A minimal client for the protocol (https://github.com/obsproject/obs-websocket/blob/master/docs/generated/protocol.md):
Hello (op 0) -> Identify (op 1, with the password hash if OBS asks) -> Identified (op 2),
then Request (op 6) / RequestResponse (op 7). Events are not subscribed: the server polls state().
"""
import base64
import hashlib
import itertools
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor

from websockets.exceptions import WebSocketException
from websockets.sync.client import ClientConnection, connect

from .i18n import Problem

log = logging.getLogger("obs")
executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="obs")

RPC_VERSION = 1
OP_HELLO, OP_IDENTIFY, OP_IDENTIFIED, OP_REQUEST, OP_RESPONSE = 0, 1, 2, 6, 7
TIMEOUT_S = 2
RETRY_S = 5  # after a failed connection, wait this long before trying again


class ObsError(Exception):
    """OBS answered a request with a failure status."""


def auth_string(password: str, salt: str, challenge: str) -> str:
    """base64(sha256(base64(sha256(password + salt)) + challenge)), as the protocol defines."""
    secret = base64.b64encode(hashlib.sha256((password + salt).encode()).digest()).decode()
    return base64.b64encode(hashlib.sha256((secret + challenge).encode()).digest()).decode()


class ObsClient:
    def __init__(self, host: str, port: int, password: str):
        self.ws: ClientConnection = connect(f"ws://{host}:{port}", subprotocols=["obswebsocket.json"],
                                            open_timeout=TIMEOUT_S, close_timeout=1)
        self._ids = itertools.count(1)
        try:
            self._identify(password)
        except Exception:
            self.ws.close()
            raise

    def _recv(self) -> dict:
        return json.loads(self.ws.recv(timeout=TIMEOUT_S))

    def _identify(self, password: str) -> None:
        hello = self._recv()
        if hello.get("op") != OP_HELLO:
            raise ConnectionError("OBS: no Hello")
        identify = {"rpcVersion": RPC_VERSION, "eventSubscriptions": 0}
        auth = hello["d"].get("authentication")
        if auth:
            identify["authentication"] = auth_string(password, auth["salt"], auth["challenge"])
        self.ws.send(json.dumps({"op": OP_IDENTIFY, "d": identify}))
        if self._recv().get("op") != OP_IDENTIFIED:  # OBS closes the socket on a wrong password
            raise ConnectionError("OBS: not identified")

    def request(self, kind: str, **data) -> dict:
        rid = str(next(self._ids))
        self.ws.send(json.dumps({"op": OP_REQUEST, "d": {"requestType": kind, "requestId": rid, "requestData": data}}))
        while True:  # skip anything that is not our answer
            msg = self._recv()
            if msg.get("op") == OP_RESPONSE and msg["d"].get("requestId") == rid:
                break
        d = msg["d"]
        if not d["requestStatus"]["result"]:
            raise ObsError(d["requestStatus"].get("comment") or kind)
        return d.get("responseData") or {}

    def close(self) -> None:
        self.ws.close()


# Errors that mean the link is gone (OBS closed, network, timeout): drop the client and reconnect later.
LINK_ERRORS = (ConnectionError, OSError, TimeoutError, WebSocketException)


class OBS:
    def __init__(self, cfg: dict, enabled: bool = True):
        self.cfg, self.enabled = cfg, enabled
        self.client: ObsClient | None = None
        self._next_try = 0.0

    def _connect(self) -> bool:
        if self.client:
            return True
        if not self.enabled or time.monotonic() < self._next_try:
            return False
        try:
            self.client = ObsClient(self.cfg.get("host", "localhost"), self.cfg.get("port", 4455), self.cfg.get("password", ""))
            log.info("Conectado a OBS")
            return True
        except (*LINK_ERRORS, KeyError, ValueError):
            self.client = None
            self._next_try = time.monotonic() + RETRY_S
            return False

    def _drop(self) -> None:
        if self.client:
            try:
                self.client.close()
            except LINK_ERRORS:
                pass
        self.client = None

    def state(self) -> dict:
        if not self._connect():
            return {"connected": False}
        try:
            scenes = self.client.request("GetSceneList")
            rec = self.client.request("GetRecordStatus")
            stream = self.client.request("GetStreamStatus")
        except (*LINK_ERRORS, ObsError, KeyError, ValueError):
            self._drop()
            return {"connected": False}
        return {
            "connected": True,
            "scene": scenes.get("currentProgramSceneName"),
            "scenes": [s["sceneName"] for s in reversed(scenes.get("scenes", []))],  # OBS lists them bottom-up
            "recording": rec.get("outputActive", False),
            "rec_paused": rec.get("outputPaused", False),
            "rec_time": rec.get("outputTimecode", ""),
            "streaming": stream.get("outputActive", False),
        }

    def do(self, op: str, **kw) -> None:
        ops = {
            "scene": lambda: ("SetCurrentProgramScene", {"sceneName": kw["scene"]}),
            "record_toggle": lambda: ("ToggleRecord", {}),
            "record_pause_toggle": lambda: ("ToggleRecordPause", {}),
            "stream_toggle": lambda: ("ToggleStream", {}),
            "mute_toggle": lambda: ("ToggleInputMute", {"inputName": kw["input"]}),
        }
        if op not in ops:
            raise Problem("Operación OBS desconocida: {op}", op=op)
        kind, data = ops[op]()
        if not self._connect():
            raise Problem("OBS no conectado")
        try:
            self.client.request(kind, **data)
        except LINK_ERRORS:
            self._drop()
            raise Problem("OBS se desconectó")
        except ObsError as e:
            raise Problem("OBS: {error}", error=str(e))
