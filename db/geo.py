"""Utility geografiche: formattazione WGS84/DMS e provider di tile."""

from __future__ import annotations

import os
from urllib.parse import urlencode

import folium

from db.supabase_client import load_local_dotenv

TileSpec = dict[str, str]

TILE_PROVIDERS: dict[str, TileSpec] = {
    "OpenStreetMap": {
        "tiles": "OpenStreetMap",
        "attr": "© OpenStreetMap contributors",
    },
    "CARTO Voyager": {
        "tiles": "https://basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}.png",
        "attr": "© OpenStreetMap contributors © CARTO",
    },
    "OpenTopoMap": {
        "tiles": "https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
        "attr": "© OpenStreetMap contributors, SRTM | © OpenTopoMap (CC-BY-SA)",
    },
    "Esri World Imagery": {
        "tiles": (
            "https://server.arcgisonline.com/ArcGIS/rest/services/"
            "World_Imagery/MapServer/tile/{z}/{y}/{x}"
        ),
        "attr": "Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics",
    },
}

DEFAULT_PROVIDER = "OpenStreetMap"


class CartoApiKeyError(RuntimeError):
    """Raised when CARTO Voyager is selected without its API key."""


def add_base_layer(m: folium.Map, provider: str) -> None:
    """Aggiunge al ``folium.Map`` (senza layer di base) il provider scelto."""
    spec = TILE_PROVIDERS.get(provider, TILE_PROVIDERS[DEFAULT_PROVIDER])
    tiles = spec["tiles"]
    if provider == "CARTO Voyager":
        load_local_dotenv()
        api_key = os.environ.get("CARTO_API_KEY", "").strip()
        if not api_key:
            raise CartoApiKeyError(
                "Per usare CARTO Voyager configura CARTO_API_KEY nel file .env "
                "locale o nelle variabili d'ambiente."
            )
        tiles = f"{tiles}?{urlencode({'key': api_key})}"
    folium.TileLayer(
        tiles=tiles,
        attr=spec["attr"],
        name=provider,
        overlay=False,
        control=False,
    ).add_to(m)


def _split_dms(value: float) -> tuple[int, int, float]:
    """Scompone un valore decimale in gradi, minuti e secondi con carry."""
    absolute = abs(float(value))
    degrees = int(absolute)
    minutes_float = (absolute - degrees) * 60
    minutes = int(minutes_float)
    seconds = round((minutes_float - minutes) * 60, 1)
    if seconds >= 60.0:
        seconds = 0.0
        minutes += 1
    if minutes >= 60:
        minutes = 0
        degrees += 1
    return degrees, minutes, seconds


def format_dms(value: float, positive: str, negative: str) -> str:
    """Converte un valore decimale in gradi, primi e secondi."""
    hemisphere = positive if value >= 0 else negative
    degrees, minutes, seconds = _split_dms(value)
    return f"{degrees}°{minutes:02d}'{seconds:04.1f}\"{hemisphere}"


def format_dmm(value: float, positive: str, negative: str) -> str:
    """Converte un valore decimale in gradi e minuti decimali."""
    hemisphere = positive if value >= 0 else negative
    absolute = abs(float(value))
    degrees = int(absolute)
    decimal_minutes = round((absolute - degrees) * 60, 3)
    if decimal_minutes >= 60.0:
        decimal_minutes = 0.0
        degrees += 1
    return f"{degrees}°{decimal_minutes:06.3f}'{hemisphere}"


def coordinate_formats(lat: float, lon: float) -> dict[str, str]:
    """Restituisce WGS84 decimale, DMM e DMS per una coppia lat/lon."""
    return {
        "WGS84": f"{lat:.6f}, {lon:.6f}",
        "DMM": f"{format_dmm(lat, 'N', 'S')}  {format_dmm(lon, 'E', 'W')}",
        "DMS": f"{format_dms(lat, 'N', 'S')}  {format_dms(lon, 'E', 'W')}",
    }