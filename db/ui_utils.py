"""Utility condivise dall'app Streamlit."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit as st

from db.supabase_client import SupabaseConfigError, get_client

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def render_logo() -> None:
    """Render the app logo in the Streamlit sidebar and header."""
    st.logo(
        str(_ASSETS_DIR / "bivacchi-logo.svg"),
        icon_image=str(_ASSETS_DIR / "bivacchi-mark.svg"),
        size="large",
    )


def init_session_state(defaults: dict[str, Any]) -> None:
    """Seed ``st.session_state`` with ``defaults`` without overwriting values."""
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def connection_banner() -> bool:
    """Show an inline banner when Supabase is not configured.

    Returns:
        ``True`` when the connection is usable and the page can render data.
    """
    try:
        get_client()
    except SupabaseConfigError as exc:
        st.error(f"⚠️ {exc}")
        with st.expander("Come configurare l'accesso a Supabase"):
            st.markdown(
                "Crea (o completa) il file **`.streamlit/secrets.toml`**, che non "
                "viene committato, con questi valori:\n\n"
                "```toml\n"
                'SUPABASE_URL = "https://<project-ref>.supabase.co"\n'
                'SUPABASE_PUBLISHABLE_KEY = "sb_publishable_..."\n'
                "# in alternativa, per le scritture:\n"
                '# SUPABASE_SECRET_KEY = "sb_secret_..."\n'
                'ADMIN_PASSWORD = "scegli-tu-una-password"\n'
                "```\n\n"
                "Su **Streamlit Community Cloud** gli stessi valori vanno nella "
                "scheda *Secrets* dell'app."
            )
        return False
    except Exception as exc:  # pragma: no cover - network dependent
        st.error(f"⚠️ Impossibile creare il client Supabase: {exc}")
        return False

    return True


def format_quota(quota: Any) -> str:
    """Render a quota in metres, tolerating missing values."""
    if quota is None:
        return "—"
    try:
        return f"{int(quota)} m"
    except (TypeError, ValueError):
        return str(quota)


def format_posti_letto(posti: Any) -> str:
    """Render the number of beds, tolerating missing values."""
    if posti is None or posti == "":
        return "—"
    try:
        return str(int(posti))
    except (TypeError, ValueError):
        return str(posti)


def to_float(value: Any) -> float | None:
    """Best-effort float conversion used by the detail panels."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
