"""Practice servers on this computer. No test looks at a real site."""
from __future__ import annotations

import ssl
import subprocess
import threading
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

Pages = Mapping[str, tuple[int, list[tuple[str, str]], str | bytes]]


@contextmanager
def serve(pages: Pages, tls: ssl.SSLContext | None = None) -> Iterator[tuple[str, list[str]]]:
    """Gives the address, and the list of what was asked for. The page "*" answers everything else."""
    asked: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        server_version, sys_version = "practice", ""

        def do_GET(self) -> None:
            asked.append(self.path)
            status, headers, text = pages.get(self.path) or pages.get("*") or (404, [], "Not here")
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value.replace("{origin}", self.headers.get("Origin", "")))
            self.end_headers()
            self.wfile.write(text if isinstance(text, bytes) else text.encode())

        def log_message(self, format: str, *args: object) -> None:
            """Quiet."""

    class Quiet(ThreadingHTTPServer):
        def handle_error(self, request: object, client_address: object) -> None:
            """Refused encryption is expected here."""

    server = Quiet(("127.0.0.1", 0), Handler)
    if tls:
        server.socket = tls.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"{'https' if tls else 'http'}://localhost:{server.server_port}", asked
    finally:
        server.shutdown()
        server.server_close()


def certificate(folder: Path, days: int = 90, name: str = "localhost") -> Path:
    """One that signs itself, as people make for practice."""
    path = folder / f"{name}-{days}.pem"
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", path, "-out", path.with_suffix(".crt"),
         "-days", str(days), "-subj", f"/CN={name}", "-addext", f"subjectAltName=DNS:{name}"],
        check=True, capture_output=True,
    )
    path.write_text(path.read_text() + path.with_suffix(".crt").read_text())
    return path


def tls_server(cert: Path, old: bool = False) -> ssl.SSLContext:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    if old:
        context.set_ciphers("ALL:@SECLEVEL=0")
        context.minimum_version = ssl.TLSVersion.TLSv1
    return context
