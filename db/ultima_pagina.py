"""Ricorda l'ultima pagina usata e la riapre alla visita successiva.

Streamlit non ricorda la pagina da una visita all'altra: il browser si'
(``localStorage``). Due frammenti di JavaScript dentro un componente alto zero:

* :func:`ricorda_pagina` scrive l'indirizzo della pagina corrente;
* :func:`riapri_ultima_pagina` sulla Home riporta all'ultima pagina usata.

Il ripristino avviene mentre la schermata d'apertura copre l'app, quindi non si
vede nessun salto: quando la tendina sfuma la pagina e' gia' quella giusta.
"""

from __future__ import annotations

import json

import streamlit.components.v1 as components

#: Nome della chiave nel ``localStorage`` del browser.
CHIAVE = "biv-ultima-pagina"


def _esegui(codice: str) -> None:
    """Esegue uno spezzone di JavaScript in un componente invisibile."""
    components.html(f"<script>{codice}</script>", height=0, width=0)


def ricorda_pagina(percorso: str) -> None:
    """Scrive nel browser l'indirizzo della pagina che si sta guardando."""
    _esegui(
        "(function(){try{window.localStorage.setItem("
        f"{json.dumps(CHIAVE)}, {json.dumps(percorso)}"
        ");}catch(e){}})();"
    )


def riapri_ultima_pagina() -> None:
    """Sulla Home riporta all'ultima pagina usata, se c'e'."""
    _esegui(
        "(function(){try{"
        f"var ultima=window.localStorage.getItem({json.dumps(CHIAVE)});"
        "if(!ultima){return;}"
        "var qui=window.top.location.pathname;"
        "if(ultima!==qui){window.top.location.replace(ultima);}"
        "}catch(e){}})();"
    )
