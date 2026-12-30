"""Lettura e scrittura dei dati dei bivacchi su Supabase.

Le funzioni di lettura sono decorate con ``st.cache_data``; dopo ogni
scrittura :func:`invalidate_caches` svuota la cache in modo che le viste
pubbliche mostrino i dati aggiornati.
"""

from __future__ import annotations

from typing import Any, Iterable

import streamlit as st

from db.supabase_client import get_client

TABLE_BIVACCHI = "bivacchi"
TABLE_PARCHEGGI = "parcheggi"
TABLE_LINKS = "bivacco_parcheggio"
TABLE_OGGETTI = "oggetti"

CACHE_TTL = 120  # seconds


class DatabaseError(RuntimeError):
    """Errore lato database restituito in forma leggibile all'utente."""


def _run(builder: Any, action: str) -> list[dict[str, Any]]:
    """Execute a postgrest builder and return its rows as a list of dicts."""
    try:
        response = builder.execute()
    except Exception as exc:  # pragma: no cover - network dependent
        raise DatabaseError(f"{action}: {exc}") from exc

    rows = getattr(response, "data", None)
    if rows is None:
        return []
    return list(rows)


def _raise_for_error(error: Any, action: str) -> None:
    if error is not None:
        raise DatabaseError(f"{action}: {error}")


# --------------------------------------------------------------------------
# Cache
# --------------------------------------------------------------------------


def invalidate_caches() -> None:
    """Drop cached reads after a write so the UI refreshes."""
    st.cache_data.clear()


# --------------------------------------------------------------------------
# Letture
# --------------------------------------------------------------------------


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def fetch_bivacchi() -> list[dict[str, Any]]:
    """Restituisce tutti i bivacchi ordinati per nome."""
    return _run(
        get_client().table(TABLE_BIVACCHI).select("*").order("nome"),
        "Lettura bivacchi fallita",
    )


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def fetch_parcheggi() -> list[dict[str, Any]]:
    """Restituisce tutti i parcheggi ordinati per nome."""
    return _run(
        get_client().table(TABLE_PARCHEGGI).select("*").order("nome"),
        "Lettura parcheggi fallita",
    )


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def fetch_links() -> list[dict[str, Any]]:
    """Restituisce i collegamenti bivacco ↔ parcheggio."""
    return _run(
        get_client().table(TABLE_LINKS).select(
            "bivacco_id, parcheggio_id, distanza_km, tempo_percorrenza_min"
        ),
        "Lettura collegamenti fallita",
    )


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def fetch_oggetti() -> list[dict[str, Any]]:
    """Restituisce tutti gli accessori ordinati per bivacco e nome."""
    return _run(
        get_client().table(TABLE_OGGETTI)
        .select("*")
        .order("bivacco_id")
        .order("nome"),
        "Lettura accessori fallita",
    )


def fetch_bivacco_by_id(bivacco_id: int) -> dict[str, Any] | None:
    """Restituisce un bivacco per id, o ``None`` se non esiste."""
    rows = _run(
        get_client().table(TABLE_BIVACCHI).select("*").eq("id", bivacco_id).limit(1),
        "Lettura bivacco fallita",
    )
    return rows[0] if rows else None


# --------------------------------------------------------------------------
# Aggregazioni per la UI
# --------------------------------------------------------------------------


def bivacco_parcheggi(bivacco_id: int) -> list[dict[str, Any]]:
    """Parcheggi collegati a un bivacco, con distanza e tempo."""
    parcheggi = {p["id"]: p for p in fetch_parcheggi()}
    result: list[dict[str, Any]] = []
    for link in fetch_links():
        if link["bivacco_id"] != bivacco_id:
            continue
        parcheggio = parcheggi.get(link["parcheggio_id"])
        if parcheggio is None:
            continue
        result.append(
            {
                **parcheggio,
                "distanza_km": link.get("distanza_km"),
                "tempo_percorrenza_min": link.get("tempo_percorrenza_min"),
            }
        )
    return sorted(result, key=lambda item: item["nome"].lower())


def oggetti_of_bivacco(bivacco_id: int) -> list[dict[str, Any]]:
    """Accessori presenti in un bivacco."""
    return [o for o in fetch_oggetti() if o["bivacco_id"] == bivacco_id]


def parcheggio_bivacchi(parcheggio_id: int) -> list[dict[str, Any]]:
    """Bivacchi collegati a un parcheggio."""
    bivacchi = {b["id"]: b for b in fetch_bivacchi()}
    result: list[dict[str, Any]] = []
    for link in fetch_links():
        if link["parcheggio_id"] != parcheggio_id:
            continue
        bivacco = bivacchi.get(link["bivacco_id"])
        if bivacco is None:
            continue
        result.append(
            {
                **bivacco,
                "distanza_km": link.get("distanza_km"),
                "tempo_percorrenza_min": link.get("tempo_percorrenza_min"),
            }
        )
    return sorted(result, key=lambda item: item["nome"].lower())


def link_counts() -> dict[int, int]:
    """Numero di parcheggi collegati per ogni bivacco."""
    counts: dict[int, int] = {}
    for link in fetch_links():
        counts[link["bivacco_id"]] = counts.get(link["bivacco_id"], 0) + 1
    return counts


# --------------------------------------------------------------------------
# Validazione
# --------------------------------------------------------------------------


def _clean_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _clean_int(value: Any, field: str, minimum: int | None = None) -> int | None:
    text = _clean_str(value)
    if text is None:
        return None
    try:
        number = int(float(text))
    except ValueError as exc:
        raise ValueError(f"{field}: valore non numerico ({value})") from exc
    if minimum is not None and number < minimum:
        raise ValueError(f"{field}: il valore minimo è {minimum}")
    return number


def _clean_float(value: Any, field: str) -> float | None:
    text = _clean_str(value)
    if text is None:
        return None
    try:
        return float(text.replace(",", "."))
    except ValueError as exc:
        raise ValueError(f"{field}: valore non numerico ({value})") from exc


def _validate_latlon(lat: float | None, lon: float | None) -> tuple[float, float]:
    if lat is None or lon is None:
        raise ValueError("Latitudine e longitudine sono obbligatorie.")
    if not -90.0 <= lat <= 90.0:
        raise ValueError("La latitudine deve essere compresa tra -90 e 90.")
    if not -180.0 <= lon <= 180.0:
        raise ValueError("La longitudine deve essere compresa tra -180 e 180.")
    return lat, lon


def normalize_bivacco(payload: dict[str, Any]) -> dict[str, Any]:
    """Valida e normalizza i campi di un bivacco."""
    nome = _clean_str(payload.get("nome"))
    if not nome:
        raise ValueError("Il nome del bivacco è obbligatorio.")

    lat, lon = _validate_latlon(
        _clean_float(payload.get("lat"), "Latitudine"),
        _clean_float(payload.get("lon"), "Longitudine"),
    )

    data: dict[str, Any] = {
        "nome": nome,
        "lat": lat,
        "lon": lon,
        "quota": _clean_int(payload.get("quota"), "Quota"),
        "descrizione": _clean_str(payload.get("descrizione")),
        "stufa_presente": bool(payload.get("stufa_presente")),
        "link_utile": _clean_str(payload.get("link_utile")),
    }
    return data


def normalize_parcheggio(payload: dict[str, Any]) -> dict[str, Any]:
    """Valida e normalizza i campi di un parcheggio."""
    nome = _clean_str(payload.get("nome"))
    if not nome:
        raise ValueError("Il nome del parcheggio è obbligatorio.")

    lat, lon = _validate_latlon(
        _clean_float(payload.get("lat"), "Latitudine"),
        _clean_float(payload.get("lon"), "Longitudine"),
    )

    return {
        "nome": nome,
        "lat": lat,
        "lon": lon,
        "descrizione": _clean_str(payload.get("descrizione")),
        "posti_auto": _clean_int(payload.get("posti_auto"), "Posti auto", minimum=0),
    }


def normalize_oggetto(payload: dict[str, Any]) -> dict[str, Any]:
    """Valida e normalizza i campi di un accessorio."""
    nome = _clean_str(payload.get("nome"))
    if not nome:
        raise ValueError("Il nome dell'accessorio è obbligatorio.")

    bivacco_id = _clean_int(payload.get("bivacco_id"), "Bivacco")
    if bivacco_id is None:
        raise ValueError("Seleziona il bivacco a cui collegare l'accessorio.")

    quantita = _clean_int(payload.get("quantita"), "Quantità", minimum=0)

    return {
        "bivacco_id": bivacco_id,
        "nome": nome,
        "quantita": 1 if quantita is None else quantita,
        "categoria": _clean_str(payload.get("categoria")),
        "note": _clean_str(payload.get("note")),
    }


# --------------------------------------------------------------------------
# Scritture: bivacchi
# --------------------------------------------------------------------------


def create_bivacco(payload: dict[str, Any]) -> dict[str, Any]:
    """Inserisce un bivacco e restituisce la riga creata."""
    data = normalize_bivacco(payload)
    rows = _insert(TABLE_BIVACCHI, data, "Inserimento bivacco fallito")
    invalidate_caches()
    return rows[0] if rows else {}


def update_bivacco(bivacco_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Aggiorna un bivacco esistente."""
    data = normalize_bivacco(payload)
    rows = _update(TABLE_BIVACCHI, "id", bivacco_id, data, "Aggiornamento bivacco fallito")
    invalidate_caches()
    return rows[0] if rows else {}


def delete_bivacco(bivacco_id: int) -> None:
    """Elimina un bivacco (accessori e collegamenti cadono in cascata)."""
    _delete(TABLE_BIVACCHI, "id", bivacco_id, "Eliminazione bivacco fallita")
    invalidate_caches()


# --------------------------------------------------------------------------
# Scritture: parcheggi
# --------------------------------------------------------------------------


def create_parcheggio(payload: dict[str, Any]) -> dict[str, Any]:
    """Inserisce un parcheggio."""
    data = normalize_parcheggio(payload)
    rows = _insert(TABLE_PARCHEGGI, data, "Inserimento parcheggio fallito")
    invalidate_caches()
    return rows[0] if rows else {}


def update_parcheggio(parcheggio_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Aggiorna un parcheggio esistente."""
    data = normalize_parcheggio(payload)
    rows = _update(
        TABLE_PARCHEGGI, "id", parcheggio_id, data, "Aggiornamento parcheggio fallito"
    )
    invalidate_caches()
    return rows[0] if rows else {}


def delete_parcheggio(parcheggio_id: int) -> None:
    """Elimina un parcheggio e i suoi collegamenti."""
    _delete(TABLE_LINKS, "parcheggio_id", parcheggio_id, "Eliminazione collegamenti fallita")
    _delete(TABLE_PARCHEGGI, "id", parcheggio_id, "Eliminazione parcheggio fallita")
    invalidate_caches()


# --------------------------------------------------------------------------
# Scritture: collegamenti bivacco ↔ parcheggio
# --------------------------------------------------------------------------


def set_bivacco_parcheggi(
    bivacco_id: int,
    parcheggio_ids: Iterable[int],
    lags: dict[int, dict[str, Any]] | None = None,
) -> None:
    """Sostituisce i parcheggi collegati a un bivacco.

    Args:
        bivacco_id: id del bivacco.
        parcheggio_ids: id dei parcheggi da collegare.
        lags: dettagli facoltativi per parcheggio (``distanza_km`` e
            ``tempo_percorrenza_min``).
    """
    ids = sorted({int(pid) for pid in parcheggio_ids})
    lags = lags or {}

    _delete(TABLE_LINKS, "bivacco_id", bivacco_id, "Eliminazione collegamenti fallita")

    if not ids:
        invalidate_caches()
        return

    rows: list[dict[str, Any]] = []
    for pid in ids:
        detail = lags.get(pid, {})
        rows.append(
            {
                "bivacco_id": bivacco_id,
                "parcheggio_id": pid,
                "distanza_km": _clean_float(detail.get("distanza_km"), "Distanza km"),
                "tempo_percorrenza_min": _clean_int(
                    detail.get("tempo_percorrenza_min"), "Tempo (min)", minimum=0
                ),
            }
        )

    try:
        get_client().table(TABLE_LINKS).insert(rows).execute()
    except Exception as exc:  # pragma: no cover - network dependent
        raise DatabaseError(f"Inserimento collegamenti fallito: {exc}") from exc

    invalidate_caches()


# --------------------------------------------------------------------------
# Scritture: accessori
# --------------------------------------------------------------------------


def create_oggetto(payload: dict[str, Any]) -> dict[str, Any]:
    """Inserisce un accessorio legato a un bivacco."""
    data = normalize_oggetto(payload)
    rows = _insert(TABLE_OGGETTI, data, "Inserimento accessorio fallito")
    invalidate_caches()
    return rows[0] if rows else {}


def update_oggetto(oggetto_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Aggiorna un accessorio esistente."""
    data = normalize_oggetto(payload)
    rows = _update(
        TABLE_OGGETTI, "id", oggetto_id, data, "Aggiornamento accessorio fallito"
    )
    invalidate_caches()
    return rows[0] if rows else {}


def delete_oggetto(oggetto_id: int) -> None:
    """Elimina un accessorio."""
    _delete(TABLE_OGGETTI, "id", oggetto_id, "Eliminazione accessorio fallita")
    invalidate_caches()


# --------------------------------------------------------------------------
# Primitive di scrittura
# --------------------------------------------------------------------------


def _insert(table: str, data: dict[str, Any], action: str) -> list[dict[str, Any]]:
    try:
        response = get_client().table(table).insert(data).execute()
    except Exception as exc:  # pragma: no cover - network dependent
        raise DatabaseError(f"{action}: {exc}") from exc
    _raise_for_error(getattr(response, "error", None), action)
    return list(response.data or [])


def _update(
    table: str, key: str, value: Any, data: dict[str, Any], action: str
) -> list[dict[str, Any]]:
    try:
        response = (
            get_client().table(table).update(data).eq(key, value).execute()
        )
    except Exception as exc:  # pragma: no cover - network dependent
        raise DatabaseError(f"{action}: {exc}") from exc
    _raise_for_error(getattr(response, "error", None), action)
    return list(response.data or [])


def _delete(table: str, key: str, value: Any, action: str) -> None:
    try:
        response = get_client().table(table).delete().eq(key, value).execute()
    except Exception as exc:  # pragma: no cover - network dependent
        raise DatabaseError(f"{action}: {exc}") from exc
    _raise_for_error(getattr(response, "error", None), action)
