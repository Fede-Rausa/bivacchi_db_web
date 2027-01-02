"""Tracce GPX dei sentieri parcheggio → bivacco.

La traccia di ogni collegamento sta nel testo della colonna
``bivacco_parcheggio.traccia_gpx``. Qui quel testo viene letto: i punti per
disegnare la linea sulla mappa, lo sviluppo in km e il dislivello positivo
cumulato, cioe' la somma dei soli tratti in salita letti dalla quota di ogni
punto.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from functools import lru_cache
from math import asin, cos, radians, sin, sqrt
from typing import Any

RAGGIO_TERRA_M = 6371000.0


class TracciaError(ValueError):
    """Il testo non e' una traccia GPX leggibile."""


def _nome_tag(elemento: ET.Element) -> str:
    """Nome del tag senza namespace (GPX 1.0 e 1.1 usano namespace diversi)."""
    return elemento.tag.rsplit("}", 1)[-1]


def distanza_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distanza in metri tra due punti (lat, lon) sulla sfera terrestre."""
    lat1, lat2 = radians(a[0]), radians(b[0])
    delta_lat = lat2 - lat1
    delta_lon = radians(b[1] - a[1])
    h = (
        sin(delta_lat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    )
    return 2 * RAGGIO_TERRA_M * asin(sqrt(h))


@lru_cache(maxsize=256)
def _leggi(testo: str) -> dict[str, Any]:
    try:
        radice = ET.fromstring(testo)
    except ET.ParseError as exc:
        raise TracciaError(f"GPX non valido: {exc}") from exc

    punti: list[tuple[float, float, float | None]] = []
    for nodo in radice.iter():
        if _nome_tag(nodo) != "trkpt":
            continue
        try:
            lat = float(nodo.get("lat") or "")
            lon = float(nodo.get("lon") or "")
        except ValueError:
            continue
        quota: float | None = None
        for figlio in nodo:
            if _nome_tag(figlio) == "ele":
                try:
                    quota = float((figlio.text or "").strip())
                except ValueError:
                    quota = None
                break
        punti.append((lat, lon, quota))

    if len(punti) < 2:
        raise TracciaError("La traccia GPX ha meno di due punti.")

    sviluppo = 0.0
    dislivello = 0.0
    for indice in range(1, len(punti)):
        sviluppo += distanza_m(punti[indice - 1][:2], punti[indice][:2])
        prima, dopo = punti[indice - 1][2], punti[indice][2]
        if prima is not None and dopo is not None and dopo > prima:
            dislivello += dopo - prima

    quote = [quota for _, _, quota in punti if quota is not None]
    return {
        "punti": [[lat, lon] for lat, lon, _ in punti],
        "punti_n": len(punti),
        "sviluppo_km": round(sviluppo / 1000.0, 2),
        "dislivello_m": int(round(dislivello)),
        "quota_min": int(round(min(quote))) if quote else None,
        "quota_max": int(round(max(quote))) if quote else None,
    }


def leggi_traccia(testo: str | None) -> dict[str, Any]:
    """Punti, sviluppo (km) e dislivello (m) di una traccia GPX."""
    if not testo or not testo.strip():
        raise TracciaError("Traccia GPX vuota.")
    return dict(_leggi(testo.strip()))


def riassunto_traccia(testo: str | None) -> str:
    """Riga breve da mostrare accanto alla traccia, vuota se non si legge."""
    try:
        dati = leggi_traccia(testo)
    except TracciaError:
        return ""
    return (
        f"{dati['sviluppo_km']:.2f} km · +{dati['dislivello_m']} m · "
        f"{dati['punti_n']} punti"
    )


def punti_traccia(testo: str | None) -> list[list[float]]:
    """Solo i punti (lat, lon) della traccia, per disegnarla sulla mappa."""
    try:
        return leggi_traccia(testo)["punti"]
    except TracciaError:
        return []
