"""Runs the web server in the background of the desktop app. Nothing here depends on macOS."""

from __future__ import annotations

import errno
import json
import socket
import threading
import urllib.request
from collections.abc import Callable

import uvicorn
from fastapi import FastAPI

# The Chrome extension looks for PhishGuard on this address, so the port is never changed silently.
HOST = "127.0.0.1"
PORT = 8000


class PortInUseError(RuntimeError):
    pass


def is_phishguard(port: int = PORT) -> bool:
    """True when the program that already holds the port is another PhishGuard."""
    # An empty ProxyHandler keeps a system-wide proxy away from the loopback request.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(f"http://{HOST}:{port}/api/health", timeout=3) as response:
            payload = json.load(response)
    except (OSError, ValueError):
        return False
    return isinstance(payload, dict) and "model_loaded" in payload


class LocalServer:
    """Reserves the port at once and serves on it from a background thread."""

    def __init__(self, port: int = PORT) -> None:
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # Allows an immediate restart; a port with an active listener is still refused.
        self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self._socket.bind((HOST, port))
            self._socket.listen()  # A second copy sees the port as taken while the model still loads.
        except OSError as error:
            self._socket.close()
            if error.errno == errno.EADDRINUSE:
                raise PortInUseError(f"Port {port} is in use") from error
            raise
        self.url = f"http://{HOST}:{self._socket.getsockname()[1]}"
        self._server: uvicorn.Server | None = None
        self._thread: threading.Thread | None = None

    def start(
        self,
        create_app: Callable[[], FastAPI],
        on_ready: Callable[[], None],
        on_error: Callable[[Exception], None],
    ) -> None:
        def run() -> None:
            try:
                # access_log stays off because search terms are part of the request path.
                config = uvicorn.Config(create_app(), log_config=None, access_log=False)
                self._server = _NotifyingServer(config, on_ready)
                self._server.run(sockets=[self._socket])
                if not self._server.started:
                    raise RuntimeError("The server stopped during startup")
            except Exception as error:  # noqa: BLE001 - reported to the user by the caller
                on_error(error)

        self._thread = threading.Thread(target=run, name="phishguard-server", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 5) -> None:
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None:
            self._thread.join(timeout)
        self._socket.close()


class _NotifyingServer(uvicorn.Server):
    def __init__(self, config: uvicorn.Config, on_ready: Callable[[], None]) -> None:
        super().__init__(config)
        self._on_ready = on_ready

    async def startup(self, sockets: list[socket.socket] | None = None) -> None:
        await super().startup(sockets=sockets)
        if self.started:
            self._on_ready()
