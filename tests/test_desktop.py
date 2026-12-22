import http.server
import threading

import pytest

from phishguard.api.app import create_app
from phishguard.desktop.server import LocalServer, PortInUseError, is_phishguard


def _port(server: LocalServer) -> int:
    return int(server.url.rsplit(":", 1)[1])


def test_server_starts_answers_and_stops(detector, tmp_path):
    ready, errors = threading.Event(), []
    server = LocalServer(port=0)
    port = _port(server)
    server.start(lambda: create_app(detector, tmp_path / "db.sqlite", tmp_path), ready.set, errors.append)
    try:
        assert ready.wait(10), errors
        assert is_phishguard(port)
        with pytest.raises(PortInUseError):
            LocalServer(port)
    finally:
        server.stop()
    assert not errors
    assert not is_phishguard(port)
    LocalServer(port).stop()  # The port is free again straight away.


def test_startup_failure_is_reported():
    failed, errors = threading.Event(), []

    def broken():
        raise RuntimeError("broken model")

    server = LocalServer(port=0)
    server.start(broken, lambda: None, lambda error: (errors.append(str(error)), failed.set()))
    assert failed.wait(10)
    assert errors == ["broken model"]
    server.stop()


def test_other_program_is_not_mistaken_for_phishguard():
    other = http.server.ThreadingHTTPServer(("127.0.0.1", 0), http.server.BaseHTTPRequestHandler)
    threading.Thread(target=other.serve_forever, daemon=True).start()
    try:
        assert not is_phishguard(other.server_port)
    finally:
        other.shutdown()
        other.server_close()
