"""Encryption: is everything between a visitor and the server unreadable to others?"""
from __future__ import annotations

import socket
import ssl
import warnings
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

import httpx

from paraxyte.exceptions.errors import ScanFailed, ServerError
from paraxyte.probes.base import Probe
from paraxyte.schemas import Finding, Server, Severity
from paraxyte.servers.visit import follow, on_this_computer

SOON = timedelta(days=14)
OLD = {"TLS 1.0": ssl.TLSVersion.TLSv1, "TLS 1.1": ssl.TLSVersion.TLSv1_1}
# this computer could not even offer the old version, so nothing is known about the server
NOT_OFFERED = ("NO_PROTOCOLS_AVAILABLE", "NO_CIPHERS_AVAILABLE", "UNSUPPORTED_PROTOCOL")


class Encryption(Probe):
    name = "encryption"
    checks = "encryption between visitors and the server"

    def look(self, server: Server, timeout: int) -> list[Finding]:
        parts = urlsplit(server.url)
        if parts.scheme == "http":
            if on_this_computer(server.url):
                raise ScanFailed("a server on your own computer has no encryption. Check the live address for this.")
            return [self.finding("no-encryption", "The site is not encrypted", Severity.CRITICAL, server.url)]
        host, port = parts.hostname or "", parts.port or 443
        found = [*self._certificate(server, host, port, timeout), *self._old_versions(server, host, port, timeout)]
        return found if port != 443 else [*found, *self._plain_door(server, host, timeout)]

    def _certificate(self, server: Server, host: str, port: int, timeout: float) -> list[Finding]:
        try:
            ends = certificate_end(host, port, timeout)
        except ssl.SSLCertVerificationError as exc:
            title = f"Browsers do not trust the certificate: {exc.verify_message}"
            return [self.finding("bad-certificate", title, Severity.HIGH, server.url)]
        except (OSError, ValueError) as exc:
            raise ScanFailed(f"the certificate could not be read: {exc}") from exc
        if ends - datetime.now(UTC) > SOON:
            return []
        title = f"The certificate stops working on {ends:%d %B %Y}"
        return [self.finding("certificate-ends-soon", title, Severity.MEDIUM, server.url)]

    def _old_versions(self, server: Server, host: str, port: int, timeout: float) -> list[Finding]:
        accepted = [name for name, version in OLD.items() if accepts(host, port, version, timeout)]
        if not accepted:
            return []
        title = f"Old, broken encryption is still accepted: {' and '.join(accepted)}"
        return [self.finding("old-encryption", title, Severity.MEDIUM, server.url)]

    def _plain_door(self, server: Server, host: str, timeout: float) -> list[Finding]:
        """Someone who types the address without https:// must end up on the encrypted site."""
        plain = f"http://{host}"
        try:
            page = follow(plain, timeout)
        except (httpx.HTTPError, ServerError):
            return []       # nothing answers there, or it leads to another site
        if page.url.startswith("https://"):
            return []
        title = "The site also works without encryption"
        return [self.finding("unencrypted-visits", title, Severity.HIGH, plain)]


def certificate_end(host: str, port: int, timeout: float) -> datetime:
    context = ssl.create_default_context()
    with (
        socket.create_connection((host, port), timeout) as plain,
        context.wrap_socket(plain, server_hostname=host) as secure,
    ):
        certificate = secure.getpeercert() or {}
    return datetime.fromtimestamp(ssl.cert_time_to_seconds(str(certificate["notAfter"])), UTC)


def accepts(host: str, port: int, version: ssl.TLSVersion, timeout: float) -> bool:
    try:
        context = old_context(version)
        with (
            socket.create_connection((host, port), timeout) as plain,
            context.wrap_socket(plain, server_hostname=host),
        ):
            return True
    except (ssl.SSLError, ValueError) as exc:
        if any(reason in str(exc) for reason in NOT_OFFERED):
            raise ScanFailed("this computer cannot make old connections, so it cannot tell if the server does.") from exc
        return False
    except OSError:
        return False        # the server hung up, which is one way to refuse


def old_context(version: ssl.TLSVersion) -> ssl.SSLContext:
    """Nothing is sent over it. It only asks if the server would accept."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
    context.set_ciphers("ALL:@SECLEVEL=0")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        context.minimum_version = context.maximum_version = version
    return context
