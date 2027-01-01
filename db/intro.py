"""Apertura dell'app: il marchio a schermo intero, poi la dissolvenza nell'app.

All'apertura il browser deve vedere subito il marchio dei bivacchi, non una
schermata che si disegna a pezzi: il logo e' completo dal primo fotogramma e
resta fermo mentre l'app, sotto, carica i dati. Quando la tendina sfuma l'app
e' gia' composta, quindi non si vede nessun passaggio intermedio.

Tutto e' HTML e CSS: nessun JavaScript, nessuna immagine, nessuna richiesta di
rete. La tendina pesa meno di 6 kB e non rallenta l'avvio.

Mentre la tendina e' a schermo l'app resta invisibile: :func:`bootstrap` va
chiamata come prima istruzione Streamlit dopo ``st.set_page_config``, cosi' il
CSS che la nasconde viaggia nel primo frammento che il browser riceve e non si
vede l'interfaccia disegnarsi sotto l'intro. L'app non e' ferma: Streamlit
esegue lo script e carica i dati dietro la tendina, e la dissolvenza scopre
una pagina gia' pronta.
"""

from __future__ import annotations

import streamlit as st

SESSION_KEY = "intro_mostrata"

#: Secondi dopo i quali la tendina ha finito di sparire.
DURATA_SECONDI = 4.7

#: Secondo in cui comincia la dissolvenza finale (e l'app torna visibile).
INIZIO_DISSOLVENZA = 3.8

_PAROLA = "BIVACCHI"
_INIZIO_LETTERE = 0.35
_PASSO_LETTERE = 0.09

_CSS = """
<style>
.biv-intro {
  position: fixed;
  inset: 0;
  z-index: 999999;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #FAFAF6;
  pointer-events: none;
  visibility: visible;
  animation: biv-esci 0.9s ease-in __DISSOLVENZA__s forwards;
}
.biv-intro__stage {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  animation: biv-ingrandisci 0.9s ease-in __DISSOLVENZA__s forwards;
}
/* Il marchio e' completo dal primo fotogramma: niente elementi che partono
   da opacity 0, altrimenti per qualche istante si vedrebbe un cerchio vuoto. */
.biv-intro__mark {
  width: clamp(150px, 18vw, 210px);
  height: clamp(150px, 18vw, 210px);
  display: block;
  transform-origin: 50% 50%;
  animation: biv-respiro 3.4s ease-in-out 1.9s infinite alternate;
}
.biv-intro__word {
  display: flex;
  gap: 2px;
  font-family: Georgia, serif;
  font-weight: 700;
  font-size: clamp(26px, 3.2vw, 40px);
  line-height: 1;
  letter-spacing: 3px;
  color: #243B2E;
}
.biv-intro__word span {
  display: inline-block;
  opacity: 0;
  animation: biv-su 0.8s cubic-bezier(0.2, 0.8, 0.3, 1) both;
}
.biv-intro__tagline {
  font-family: Arial, sans-serif;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 3.4px;
  color: #58705A;
  opacity: 0;
  animation: biv-appari 0.7s ease-out 1.15s both;
}
/* L'app resta invisibile dal primo fotogramma, cosi' non si vede nessuna
   schermata disegnarsi sotto l'intro. La visibilita' si eredita ma un figlio
   puo' riaccenderla: la tendina ha ``visibility: visible`` e resta l'unica
   cosa a schermo. Il contenuto torna visibile quando la tendina comincia a
   svanire, cosi' la dissolvenza scopre l'app invece di un foglio vuoto. */
[data-testid="stAppViewContainer"] {
  visibility: hidden;
  animation: biv-mostra 0s linear __DISSOLVENZA__s forwards;
}
/* Barra laterale, intestazione e indicatore di stato stanno sopra la tendina,
   quindi restano nascosti fino alla fine e rientrano in dissolvenza. */
[data-testid="stSidebar"],
[data-testid="stHeader"],
[data-testid="stStatusWidget"] {
  visibility: hidden;
  opacity: 0;
  animation: biv-torna 0.35s ease-out __DURATA__s forwards;
}
@keyframes biv-su {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes biv-appari {
  from { opacity: 0; }
  to { opacity: 1; }
}
@keyframes biv-respiro {
  from { transform: scale(1); }
  to { transform: scale(1.035); }
}
@keyframes biv-esci {
  to { opacity: 0; visibility: hidden; }
}
@keyframes biv-mostra {
  to { visibility: visible; }
}
@keyframes biv-torna {
  to { visibility: visible; opacity: 1; }
}
@keyframes biv-ingrandisci {
  to { transform: scale(1.04); }
}
@media (prefers-reduced-motion: reduce) {
  .biv-intro { display: none; }
  [data-testid="stAppViewContainer"],
  [data-testid="stSidebar"],
  [data-testid="stHeader"],
  [data-testid="stStatusWidget"] {
    visibility: visible;
    opacity: 1;
    animation: none;
  }
}
</style>
"""

_MARK = """
<svg class="biv-intro__mark" viewBox="0 0 112 112" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <circle cx="56" cy="56" r="53" fill="#F4F3E9" stroke="#BCCBB8" stroke-width="3"/>
  <circle cx="83" cy="26" r="8" fill="#D38B3C"/>
  <path d="m12 81 30-42 19 24 14-18 25 36Z" fill="#78945B"/>
  <path d="m42 39 9 13-9-4-8 10Z" fill="#F4F3E9"/>
  <path d="m75 45 8 12-8-3-7 9Z" fill="#F4F3E9"/>
  <path d="m21 83 21-29 21 29Z" fill="#356B4B"/>
  <path d="m60 84 15-23 19 23Z" fill="#2D5940"/>
  <path d="M40 80V65l15-11 16 11v15Z" fill="#D38B3C" stroke="#704C2D" stroke-width="3" stroke-linejoin="round"/>
  <path d="m37 66 18-14 19 14" fill="none" stroke="#704C2D" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
  <rect x="52" y="68" width="8" height="12" rx="1" fill="#F4F3E9"/>
</svg>
"""


def _lettere() -> str:
    """Le lettere del nome, ognuna con il suo ritardo."""
    return "".join(
        f'<span style="animation-delay:{_INIZIO_LETTERE + i * _PASSO_LETTERE:.2f}s">{lettera}</span>'
        for i, lettera in enumerate(_PAROLA)
    )


def intro_html() -> str:
    """Restituisce l'HTML e il CSS della schermata d'apertura (nessun JavaScript)."""
    css = _CSS.replace("__DISSOLVENZA__", f"{INIZIO_DISSOLVENZA:g}").replace(
        "__DURATA__", f"{DURATA_SECONDI:g}"
    )
    return (
        css
        + '<div class="biv-intro" aria-hidden="true">'
        + '<div class="biv-intro__stage">'
        + _MARK
        + f'<div class="biv-intro__word">{_lettere()}</div>'
        + '<div class="biv-intro__tagline">ESPLORA LE ALPI</div>'
        + "</div></div>"
    )


def bootstrap() -> None:
    """Nasconde l'app e mostra la schermata d'apertura, una sola volta per sessione.

    Va chiamata come prima istruzione Streamlit dopo ``st.set_page_config``,
    prima di qualsiasi import pesante o lettura dal database: il CSS che copre
    l'app deve arrivare al browser nel primo frammento, altrimenti per un
    istante si vedono le schermate dell'app sovrapporsi alla tendina.
    """
    if st.session_state.get(SESSION_KEY):
        return
    st.session_state[SESSION_KEY] = True
    st.markdown(intro_html(), unsafe_allow_html=True)
