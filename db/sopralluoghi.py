"""Logica dei sopralluoghi, senza dipendenze da Streamlit.

Qui stanno solo funzioni pure sui dati già letti dal database: servono alla
mappa (colori e filtro per partecipante) e ai test.
"""

from __future__ import annotations

from typing import Any, Iterable


def riepilogo_per_bivacco(
    sopralluoghi: Iterable[dict[str, Any]],
    partecipanti: Iterable[dict[str, Any]],
    utenti: Iterable[dict[str, Any]] | None = None,
) -> dict[int, dict[str, Any]]:
    """Riepiloga i sopralluoghi per bivacco.

    Args:
        sopralluoghi: righe della tabella ``sopralluoghi`` (id, data, bivacco_id).
        partecipanti: righe di ``sopralluogo_utenti`` (sopralluogo_id, utente_id).
        utenti: righe di ``utenti`` (id, nome), per i nomi dei partecipanti.

    Returns:
        ``{bivacco_id: {"numero": n, "ultima": "AAAA-MM-GG" | None,
        "utenti": set[int], "nomi": [str]}}``
    """
    nomi = {int(u["id"]): str(u["nome"]) for u in (utenti or [])}
    per_sopralluogo: dict[int, set[int]] = {}
    for link in partecipanti:
        per_sopralluogo.setdefault(int(link["sopralluogo_id"]), set()).add(
            int(link["utente_id"])
        )

    riepilogo: dict[int, dict[str, Any]] = {}
    for riga in sopralluoghi:
        bivacco_id = int(riga["bivacco_id"])
        voce = riepilogo.setdefault(
            bivacco_id, {"numero": 0, "ultima": None, "utenti": set()}
        )
        voce["numero"] += 1
        data = str(riga.get("data") or "")[:10] or None
        if data and (voce["ultima"] is None or data > voce["ultima"]):
            voce["ultima"] = data
        voce["utenti"] |= per_sopralluogo.get(int(riga["id"]), set())

    for voce in riepilogo.values():
        voce["nomi"] = sorted(nomi.get(uid, "utente rimosso") for uid in voce["utenti"])
    return riepilogo


def bivacchi_visitati(
    riepilogo: dict[int, dict[str, Any]], utente_id: int | None = None
) -> set[int]:
    """Id dei bivacchi con almeno un sopralluogo, eventualmente di un solo utente."""
    if utente_id is None:
        return set(riepilogo)
    return {
        bivacco_id
        for bivacco_id, voce in riepilogo.items()
        if int(utente_id) in voce.get("utenti", set())
    }


def voce_bivacco(
    riepilogo: dict[int, dict[str, Any]], bivacco_id: int | Any
) -> dict[str, Any]:
    """Voce del riepilogo per un bivacco, vuota se non ci sono sopralluoghi."""
    return riepilogo.get(
        int(bivacco_id),
        {"numero": 0, "ultima": None, "utenti": set(), "nomi": []},
    )


def data_italiana(valore: Any) -> str:
    """Converte una data ISO (AAAA-MM-GG) in GG/MM/AAAA."""
    testo = str(valore or "")[:10]
    if len(testo) == 10 and testo[4] == "-" and testo[7] == "-":
        return f"{testo[8:10]}/{testo[5:7]}/{testo[0:4]}"
    return testo


def descrizione_sopralluoghi(voce: dict[str, Any]) -> str:
    """Testo breve sullo stato dei sopralluoghi di un bivacco."""
    numero = int(voce.get("numero") or 0)
    if numero <= 0:
        return "Nessun sopralluogo registrato"
    testo = f"{numero} sopralluogo" if numero == 1 else f"{numero} sopralluoghi"
    ultima = voce.get("ultima")
    if ultima:
        testo += f" · ultimo il {data_italiana(ultima)}"
    nomi = voce.get("nomi") or []
    if nomi:
        testo += f" · {', '.join(nomi)}"
    return testo
