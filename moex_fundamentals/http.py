"""Minimal HTTP layer with SSL fallback and an offline fixture mode.

Corporate networks sometimes sit behind a TLS-terminating proxy whose
certificate is not in the system trust store. ``MOEX_SSL_VERIFY=0`` forces an
unverified SSL context; the default ("auto") first tries a verified request and
then falls back to an unverified one only on an SSL error.

An offline mode makes the skill reproducible in tests: when ``offline_dir`` is
passed (or ``MOEX_OFFLINE_DIR`` is set), ``get`` reads the response from a local
cache file keyed by a hash of the URL instead of hitting the network.
"""

from __future__ import annotations

import hashlib
import os
import ssl
import urllib.error
import urllib.request

DEFAULT_TIMEOUT = 25
USER_AGENT = "moex-fundamentals/0.1 (github.com/luckydenis/moex-fundamental-skill)"


class FetchError(RuntimeError):
    """Raised when a remote resource cannot be fetched."""


def cache_key(url: str) -> str:
    """Return a stable, filesystem-safe cache filename for a URL."""
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()
    return f"{digest}.bin"


def _ssl_verify_setting() -> bool | None:
    raw = os.environ.get("MOEX_SSL_VERIFY", "").strip().lower()
    if raw in ("0", "false", "no", "off", "disable"):
        return False
    if raw in ("1", "true", "yes", "on", "enable"):
        return True
    return None  # auto


def _open(url: str, timeout: int, verify: bool):
    context = None if verify else ssl._create_unverified_context()
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
    )
    return urllib.request.urlopen(request, context=context, timeout=timeout)


def _network_get(url: str, timeout: int) -> bytes:
    """Perform a network GET, retrying once with unverified SSL on cert errors."""
    verify = _ssl_verify_setting()
    modes: list[bool]
    if verify is False:
        modes = [False]
    elif verify is True:
        modes = [True]
    else:
        modes = [True, False]

    last_err: Exception | None = None
    for mode in modes:
        try:
            with _open(url, timeout, mode) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            # No point retrying an HTTP-level failure with different TLS.
            raise FetchError(f"HTTP {exc.code} for {url}") from exc
        except (urllib.error.URLError, ssl.SSLError, OSError) as exc:
            last_err = exc

    raise FetchError(f"could not fetch {url}: {last_err}") from last_err


def get(url: str, timeout: int = DEFAULT_TIMEOUT, offline_dir: str | None = None) -> bytes:
    """Return the raw bytes of ``url``.

    With ``offline_dir`` (or ``MOEX_OFFLINE_DIR``) set, read from the cache and
    never touch the network. Otherwise perform a network GET, retrying once
    with an unverified SSL context on certificate errors.
    """
    offline = offline_dir or os.environ.get("MOEX_OFFLINE_DIR")
    if offline:
        path = os.path.join(offline, cache_key(url))
        if not os.path.exists(path):
            raise FetchError(f"offline cache miss for {url} (expected {path})")
        with open(path, "rb") as fh:
            return fh.read()
    return _network_get(url, timeout)


def fetch_to(url: str, cache_dir: str, timeout: int = DEFAULT_TIMEOUT) -> bytes:
    """Fetch ``url`` over the network and persist it into ``cache_dir``.

    Used by ``tools/build_fixtures.py`` to snapshot real data for tests.
    """
    data = _network_get(url, timeout)
    os.makedirs(cache_dir, exist_ok=True)
    with open(os.path.join(cache_dir, cache_key(url)), "wb") as fh:
        fh.write(data)
    return data
