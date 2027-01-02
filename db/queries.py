"""Lettura e scrittura dei dati dei bivacchi su Supabase.

Le funzioni di lettura sono decorate con ``st.cache_data``; dopo ogni
scrittura :func:`invalidate_caches` svuota la cache in modo che le viste
pubbliche mostrino i dati aggiornati.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Iterable

import streamlit as st

from db import gpx
from db.supabase_client import get_client

TABLE_BIVACCHI = "bivacchi"
TABLE_PARCHEGGI = "parcheggi"
TABLE_LINKS = "bivacco_parcheggio"
TABLE_OGGETTI = "oggetti"
TABLE_UTENTI = "utenti"
TABLE_SOPRALLUOGHI = "sopralluoghi"
TABLE_SOPRALLUOGO_UTENTI = "sopralluogo_utenti"

CACHE_TTL = 120  # seconds

#: Nome dell'accessorio che rispecchia ``bivacchi.posti_letto``.
POSTI_LETTO = "Posti letto"


def is_posti_letto(nome: str | None) -> bool:
    """``True`` se l'accessorio e' quello dei posti letto del bivacco."""
    return (nome or "").strip().casefold() == POSTI_LETTO.casefold()


def lock_posti_letto_campi(
    data: dict[str, Any], existing: dict[str, Any] | None
) -> dict[str, Any]:
    """Lascia invariati nome e quantita' dell'accessorio «Posti letto».

    Quell'accessorio e' lo specchio di ``bivacchi.posti_letto`` (la colonna
    comanda, l'accessorio segue): nome e quantita' si cambiano solo dal form
    del bivacco, cosi' non ci sono due posti dove scrivere la stessa cosa e
    il collegamento non si puo' rompere. Descrizione e categoria restano
    modificabili.
    """
    if existing and is_posti_letto(existing.get("nome")):
        data["nome"] = existing.get("nome")
        data["quantita"] = existing.get("quantita")
    return data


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
    """Restituisce i collegamenti bivacco ↔ parcheggio.

    La traccia GPX non è compresa: pesa decine di kB per riga e serve solo
    alla mappa dei sentieri e alla scheda (vedi :func:`fetch_tracce`).
    """
    colonne = (
        "bivacco_id, parcheggio_id, sviluppo_km, dislivello_m, "
        "tempo_percorrenza_min"
    )
    try:
        return _run(
            get_client().table(TABLE_LINKS).select(colonne),
            "Lettura collegamenti fallita",
        )
    except DatabaseError:
        # Ponte per la migrazione 0006: finché il database ha ancora
        # distanza_km si legge quella, così l'app non si rompe nell'intervallo
        # tra il deploy del codice e l'applicazione della migrazione.
        righe = _run(
            get_client().table(TABLE_LINKS).select(
                "bivacco_id, parcheggio_id, distanza_km, tempo_percorrenza_min"
            ),
            "Lettura collegamenti fallita",
        )
        for riga in righe:
            riga["sviluppo_km"] = riga.pop("distanza_km", None)
            riga.setdefault("dislivello_m", None)
        return righe


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def fetch_tracce() -> dict[tuple[int, int], str]:
    """Tracce GPX dei collegamenti: ``{(bivacco_id, parcheggio_id): testo}``.

    Si leggono solo quando servono (mappa dei sentieri, scheda del bivacco):
    il testo di una traccia pesa qualche decina di kB, quindi resta fuori da
    :func:`fetch_links`, che gira a ogni ricarica delle pagine.
    """
    righe = _run(
        get_client().table(TABLE_LINKS).select(
            "bivacco_id, parcheggio_id, traccia_gpx"
        ),
        "Lettura tracce GPX fallita",
    )
    return {
        (int(riga["bivacco_id"]), int(riga["parcheggio_id"])): riga["traccia_gpx"]
        for riga in righe
        if riga.get("traccia_gpx")
    }


def fetch_tracce_bivacco(bivacco_id: int) -> dict[int, str]:
    """Tracce GPX dei parcheggi collegati a un bivacco: ``{parcheggio_id: testo}``."""
    return {
        parcheggio_id: testo
        for (bivacco, parcheggio_id), testo in fetch_tracce().items()
        if bivacco == int(bivacco_id)
    }


def fetch_traccia(bivacco_id: int, parcheggio_id: int) -> str | None:
    """Testo della traccia GPX di un collegamento, o ``None`` se non c'e'."""
    righe = _run(
        get_client()
        .table(TABLE_LINKS)
        .select("traccia_gpx")
        .eq("bivacco_id", int(bivacco_id))
        .eq("parcheggio_id", int(parcheggio_id))
        .limit(1),
        "Lettura traccia GPX fallita",
    )
    return righe[0].get("traccia_gpx") if righe else None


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


def fetch_oggetto_by_id(oggetto_id: int) -> dict[str, Any] | None:
    """Restituisce un accessorio per id, o ``None`` se non esiste."""
    rows = _run(
        get_client().table(TABLE_OGGETTI).select("*").eq("id", oggetto_id).limit(1),
        "Lettura accessorio fallita",
    )
    return rows[0] if rows else None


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
                "sviluppo_km": link.get("sviluppo_km"),
                "dislivello_m": link.get("dislivello_m"),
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
                "sviluppo_km": link.get("sviluppo_km"),
                "dislivello_m": link.get("dislivello_m"),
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
        "posti_letto": _clean_int(
            payload.get("posti_letto"), "Posti letto", minimum=0
        ),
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
        "quantita": quantita,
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
        lags: dettagli facoltativi per parcheggio (``sviluppo_km``,
            ``dislivello_m``, ``tempo_percorrenza_min``, ``traccia_gpx``).
            Una chiave assente lascia il valore che c'era: la traccia non si
            perde quando si salva la scheda senza ritoccarla. ``traccia_gpx``
            vuota cancella la traccia; se manca il dislivello viene ricavato
            dalla traccia.
    """
    ids = sorted({int(pid) for pid in parcheggio_ids})
    lags = lags or {}

    esistenti = {
        int(link["parcheggio_id"]): link
        for link in fetch_links()
        if int(link["bivacco_id"]) == int(bivacco_id)
    }
    tracce_esistenti = fetch_tracce_bivacco(bivacco_id)

    _delete(TABLE_LINKS, "bivacco_id", bivacco_id, "Eliminazione collegamenti fallita")

    if not ids:
        invalidate_caches()
        return

    rows: list[dict[str, Any]] = []
    for pid in ids:
        detail = lags.get(pid) or {}
        attuale = esistenti.get(pid, {})

        traccia = tracce_esistenti.get(pid)
        if "traccia_gpx" in detail:
            traccia = _clean_str(detail.get("traccia_gpx"))

        if "dislivello_m" in detail:
            dislivello = _clean_int(
                detail.get("dislivello_m"), "Dislivello (m)", minimum=0
            )
        else:
            dislivello = attuale.get("dislivello_m")
            if dislivello is None and traccia:
                try:
                    dislivello = gpx.leggi_traccia(traccia)["dislivello_m"]
                except gpx.TracciaError:
                    dislivello = None

        rows.append(
            {
                "bivacco_id": bivacco_id,
                "parcheggio_id": pid,
                "sviluppo_km": (
                    _clean_float(detail.get("sviluppo_km"), "Sviluppo (km)")
                    if "sviluppo_km" in detail
                    else attuale.get("sviluppo_km")
                ),
                "dislivello_m": dislivello,
                "tempo_percorrenza_min": (
                    _clean_int(
                        detail.get("tempo_percorrenza_min"), "Tempo (min)", minimum=0
                    )
                    if "tempo_percorrenza_min" in detail
                    else attuale.get("tempo_percorrenza_min")
                ),
                "traccia_gpx": traccia,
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
    """Aggiorna un accessorio esistente.

    Per «Posti letto» cambiano solo categoria e descrizione; nome e quantita'
    restano quelli del bivacco (vedi :func:`lock_posti_letto_campi`).
    """
    data = normalize_oggetto(payload)
    data = lock_posti_letto_campi(data, fetch_oggetto_by_id(oggetto_id))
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
# Sopralluoghi e partecipanti
# --------------------------------------------------------------------------


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def fetch_utenti() -> list[dict[str, Any]]:
    """Restituisce gli utenti (partecipanti ai sopralluoghi) ordinati per nome."""
    return _run(
        get_client().table(TABLE_UTENTI).select("*").order("nome"),
        "Lettura utenti fallita",
    )


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def fetch_sopralluoghi() -> list[dict[str, Any]]:
    """Restituisce i sopralluoghi, dal piu' recente."""
    return _run(
        get_client().table(TABLE_SOPRALLUOGHI)
        .select("*")
        .order("data", desc=True)
        .order("id", desc=True),
        "Lettura sopralluoghi fallita",
    )


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def fetch_sopralluogo_utenti() -> list[dict[str, Any]]:
    """Restituisce i collegamenti sopralluogo-partecipante."""
    return _run(
        get_client().table(TABLE_SOPRALLUOGO_UTENTI).select(
            "sopralluogo_id, utente_id"
        ),
        "Lettura partecipanti fallita",
    )


def _clean_date(value: Any) -> str:
    """Normalizza una data in formato ISO (AAAA-MM-GG)."""
    if value is None or value == "":
        raise ValueError("La data del sopralluogo è obbligatoria.")
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    testo = str(value).strip()
    try:
        return date.fromisoformat(testo[:10]).isoformat()
    except ValueError as exc:
        raise ValueError(
            f"Data non valida ({value}): usa il formato AAAA-MM-GG."
        ) from exc


def normalize_sopralluogo(payload: dict[str, Any]) -> dict[str, Any]:
    """Valida e normalizza i campi di un sopralluogo."""
    bivacco_id = _clean_int(payload.get("bivacco_id"), "Bivacco")
    if bivacco_id is None:
        raise ValueError("Seleziona il bivacco del sopralluogo.")
    return {
        "data": _clean_date(payload.get("data")),
        "bivacco_id": bivacco_id,
        "note": _clean_str(payload.get("note")),
    }


def ensure_utenti(nomi: Iterable[str]) -> dict[str, int]:
    """Crea gli utenti mancanti e restituisce la mappa nome -> id.

    I nomi sono confrontati senza distinguere maiuscole e minuscole, così
    "gioele" riusa l'utente "Gioele" invece di crearne un secondo.
    """
    esistenti = {str(u["nome"]).strip().lower(): int(u["id"]) for u in fetch_utenti()}
    mappa: dict[str, int] = {}
    creato = False
    for nome in nomi:
        pulito = _clean_str(nome)
        if not pulito:
            continue
        chiave = pulito.lower()
        if chiave in esistenti:
            mappa[pulito] = esistenti[chiave]
            continue
        righe = _insert(TABLE_UTENTI, {"nome": pulito}, "Inserimento utente fallito")
        nuovo_id = int(righe[0]["id"]) if righe else None
        if nuovo_id is None:
            raise DatabaseError(
                f"Inserimento utente fallito: il database non ha restituito l'id di «{pulito}»."
            )
        esistenti[chiave] = nuovo_id
        mappa[pulito] = nuovo_id
        creato = True
    if creato:
        invalidate_caches()
    return mappa


def set_sopralluogo_utenti(sopralluogo_id: int, utente_ids: Iterable[int]) -> None:
    """Sostituisce i partecipanti di un sopralluogo."""
    ids = sorted({int(uid) for uid in utente_ids})
    _delete(
        TABLE_SOPRALLUOGO_UTENTI,
        "sopralluogo_id",
        sopralluogo_id,
        "Eliminazione partecipanti fallita",
    )
    if not ids:
        invalidate_caches()
        return
    righe = [
        {"sopralluogo_id": int(sopralluogo_id), "utente_id": uid} for uid in ids
    ]
    try:
        get_client().table(TABLE_SOPRALLUOGO_UTENTI).insert(righe).execute()
    except Exception as exc:  # pragma: no cover - network dependent
        raise DatabaseError(f"Inserimento partecipanti fallito: {exc}") from exc
    invalidate_caches()


def create_sopralluogo(payload: dict[str, Any]) -> dict[str, Any]:
    """Inserisce un sopralluogo con i suoi partecipanti."""
    dati = normalize_sopralluogo(payload)
    righe = _insert(TABLE_SOPRALLUOGHI, dati, "Inserimento sopralluogo fallito")
    if not righe:
        raise DatabaseError(
            "Inserimento sopralluogo fallito: il database non ha restituito la riga creata."
        )
    nuovo = righe[0]
    partecipanti = payload.get("utente_ids") or []
    set_sopralluogo_utenti(int(nuovo["id"]), partecipanti)
    invalidate_caches()
    return nuovo


def update_sopralluogo(sopralluogo_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Aggiorna un sopralluogo e i suoi partecipanti."""
    dati = normalize_sopralluogo(payload)
    righe = _update(
        TABLE_SOPRALLUOGHI,
        "id",
        sopralluogo_id,
        dati,
        "Aggiornamento sopralluogo fallito",
    )
    set_sopralluogo_utenti(sopralluogo_id, payload.get("utente_ids") or [])
    invalidate_caches()
    return righe[0] if righe else {}


def delete_sopralluogo(sopralluogo_id: int) -> None:
    """Elimina un sopralluogo (i collegamenti ai partecipanti cadono in cascata)."""
    _delete(
        TABLE_SOPRALLUOGHI,
        "id",
        sopralluogo_id,
        "Eliminazione sopralluogo fallita",
    )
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


# Nota: la quantita' e il nome dell'accessorio «Posti letto» seguono
# bivacchi.posti_letto (trigger 0004/0005) e non si modificano da qui.
