"""Client Supabase condiviso per la dashboard dei bivacchi.

Tutti gli accessi al database passano da :func:`get_client`, che costruisce un
solo client ``supabase-py`` a partire da ``st.secrets``.
"""

from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Any

from supabase import Client, create_client


def load_local_dotenv() -> None:
    """Carica un ``.env`` locale nelle variabili d'ambiente, se presente.
    Non sovrascrive valori già impostati e non registra valori. Serve solo
    per comodità di sviluppo: in produzione si usano ``st.secrets`` o le
    variabili d'ambiente già configurate.
    """
    for directory in (Path.cwd(), *Path.cwd().parents):
        env_file = directory / ".env"
        if not env_file.is_file():
            continue
        try:
            lines = env_file.read_text(encoding="utf-8").splitlines()
        except OSError:
            return
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            name, _, value = stripped.partition("=")
            name = name.strip()
            value = value.strip().strip('"').strip("'")
            if name:
                os.environ.setdefault(name, value)
        return

_LOCK = threading.Lock()
_CLIENT: Client | None = None

URL_KEYS = ("SUPABASE_URL",)
KEY_KEYS = (
    "SUPABASE_SECRET_KEY",
    "SUPABASE_SERVICE_ROLE_KEY",
    "SUPABASE_KEY",
    "SUPABASE_PUBLISHABLE_KEY",
    "SUPABASE_ANON_KEY",
    # nomi locali accettati per comodità di sviluppo
    "secret_key",
    "public_key",
)

# Valori di default non segreti del progetto.
DEFAULT_SUPABASE_URL = "https://tigunfwvqvtlboqdmbkb.supabase.co"


class SupabaseConfigError(RuntimeError):
    """Configurazione Supabase assente o non valida."""


def _first_value(names: tuple[str, ...]) -> str | None:
    """Return the first non-empty value found among ``names``.

    Values are read from ``st.secrets`` first and from the environment second,
    so that command line scripts can reuse the same configuration.
    """
    import streamlit as st

    for name in names:
        try:
            raw: Any = st.secrets.get(name)  # type: ignore[attr-defined]
        except Exception:
            raw = None
        if isinstance(raw, str) and raw.strip():
            return raw.strip()

    for name in names:
        raw = os.environ.get(name)
        if isinstance(raw, str) and raw.strip():
            return raw.strip()

    return None


def get_credentials() -> tuple[str, str]:
    """Return ``(url, key)`` read from secrets or environment variables.

    Raises:
        SupabaseConfigError: when a key is missing.
    """
    load_local_dotenv()
    url = _first_value(URL_KEYS) or DEFAULT_SUPABASE_URL
    key = _first_value(KEY_KEYS)

    if not key:
        raise SupabaseConfigError(
            "Configurazione Supabase incompleta: manca una chiave "
            "(SUPABASE_SECRET_KEY o SUPABASE_PUBLISHABLE_KEY). Aggiungi i "
            "valori in .streamlit/secrets.toml (locale) o nella sezione "
            "Secrets di Streamlit Community Cloud."
        )
    return url, key


def build_client(url: str, key: str) -> Client:
    """Create a standalone client, e.g. for scripts outside Streamlit."""
    return create_client(url, key)


def get_client() -> Client:
    """Return the shared, lazily created Supabase client.

    The client is cached in module state so Streamlit reruns do not recreate
    the underlying HTTP session on every interaction.
    """
    global _CLIENT
    with _LOCK:
        if _CLIENT is None:
            url, key = get_credentials()
            _CLIENT = build_client(url, key)
        return _CLIENT


def reset_client() -> None:
    """Drop the cached client (used after a configuration change)."""
    global _CLIENT
    with _LOCK:
        _CLIENT = None
