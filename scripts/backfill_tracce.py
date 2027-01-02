#!/usr/bin/env python3
"""Carica dislivello e traccia GPX nei collegamenti bivacco-parcheggio.

Legge un TSV con tre colonne (``bivacco_id``, ``parcheggio_id``, ``file``) e
per ogni riga scrive in ``bivacco_parcheggio`` il contenuto del file GPX e il
dislivello positivo cumulato letto dalla traccia.

Senza ``--apply`` non scrive niente: stampa il confronto tra lo sviluppo
salvato e quello misurato sulla traccia, che è il modo per accorgersi di una
traccia agganciata al collegamento sbagliato.

Esempio:
    python scripts/backfill_tracce.py --tsv links.tsv --gpx-dir gpx \
        --dsn "$DATABASE_URL" --apply
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))

from db import gpx  # noqa: E402

SQL = """
update public.bivacco_parcheggio
   set dislivello_m = %(dislivello)s,
       traccia_gpx = %(traccia)s
       {sviluppo}
 where bivacco_id = %(bivacco_id)s
   and parcheggio_id = %(parcheggio_id)s
returning bivacco_id, parcheggio_id
"""


def leggi_tsv(percorso: Path) -> list[dict[str, str]]:
    righe = []
    for numero, linea in enumerate(percorso.read_text(encoding="utf-8").splitlines()):
        if not linea.strip() or linea.startswith("#"):
            continue
        campi = linea.split("\t")
        if numero == 0 and campi[0].strip().lower() in {"bivacco_id", "bivacco"}:
            continue
        if len(campi) < 3:
            raise SystemExit(f"Riga {numero + 1}: servono tre colonne, trovate {len(campi)}")
        righe.append(
            {
                "bivacco_id": int(campi[0]),
                "parcheggio_id": int(campi[1]),
                "file": campi[2].strip(),
            }
        )
    return righe


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tsv", required=True, type=Path)
    parser.add_argument("--gpx-dir", required=True, type=Path)
    parser.add_argument("--dsn", required=True, help="stringa di connessione Postgres")
    parser.add_argument("--apply", action="store_true", help="scrive davvero")
    parser.add_argument(
        "--sviluppo-dalla-traccia",
        action="store_true",
        help="aggiorna anche sviluppo_km con la lunghezza della traccia",
    )
    args = parser.parse_args()

    righe = leggi_tsv(args.tsv)
    if not righe:
        print("Nessuna riga nel TSV.")
        return 1

    import psycopg  # import qui: senza --apply non serve

    letti = []
    for riga in righe:
        percorso = args.gpx_dir / riga["file"]
        testo = percorso.read_text(encoding="utf-8")
        dati = gpx.leggi_traccia(testo)
        letti.append({**riga, "traccia": testo, "dati": dati})

    with psycopg.connect(args.dsn) as conn:
        with conn.cursor() as cur:
            # Prima della migrazione 0006 la colonna si chiama ancora distanza_km.
            try:
                cur.execute(
                    "select bivacco_id, parcheggio_id, sviluppo_km "
                    "from public.bivacco_parcheggio"
                )
            except psycopg.errors.UndefinedColumn:
                conn.rollback()
                cur.execute(
                    "select bivacco_id, parcheggio_id, distanza_km "
                    "from public.bivacco_parcheggio"
                )
            salvati = {
                (int(b), int(p)): km for b, p, km in cur.fetchall()
            }

        print(f"{'bivacco':>8} {'parcheggio':>11} {'punti':>6} {'disliv':>7} "
              f"{'traccia km':>10} {'salvato km':>10} {'diff':>7}")
        mancanti = 0
        for riga in letti:
            chiave = (riga["bivacco_id"], riga["parcheggio_id"])
            dati = riga["dati"]
            salvato = salvati.get(chiave)
            if salvato is None:
                print(f"{chiave[0]:>8} {chiave[1]:>11}  collegamento assente nel database")
                mancanti += 1
                continue
            diff = (dati["sviluppo_km"] - float(salvato)) / float(salvato) * 100
            print(f"{chiave[0]:>8} {chiave[1]:>11} {dati['punti_n']:>6} "
                  f"{dati['dislivello_m']:>7} {dati['sviluppo_km']:>10.2f} "
                  f"{float(salvato):>10.2f} {diff:>6.1f}%")

        if not args.apply:
            print("\nProva: nessuna scrittura. Rilancia con --apply per scrivere.")
            return 0 if not mancanti else 1

        aggiornate = 0
        with conn.cursor() as cur:
            for riga in letti:
                sviluppo = (
                    " , sviluppo_km = %(sviluppo)s"
                    if args.sviluppo_dalla_traccia
                    else ""
                )
                cur.execute(
                    SQL.format(sviluppo=sviluppo),
                    {
                        "dislivello": riga["dati"]["dislivello_m"],
                        "traccia": riga["traccia"],
                        "sviluppo": riga["dati"]["sviluppo_km"],
                        "bivacco_id": riga["bivacco_id"],
                        "parcheggio_id": riga["parcheggio_id"],
                    },
                )
                aggiornate += len(cur.fetchall())
        conn.commit()
        print(f"\nAggiornati {aggiornate} collegamenti su {len(letti)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
