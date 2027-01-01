"""Intro animata all'apertura dell'app, dopo una schermata bianca pulita.

Il marchio di ``assets/bivacchi-mark.svg`` viene ricostruito qui elemento per
elemento (sfondo, sole, montagne, neve, montagne in primo piano, baita, tetto,
porta) cosi' ognuno puo' entrare con la sua animazione e comporre il logo;
poi arrivano le lettere del nome e la riga "Esplora le Alpi". Dopo circa
cinque secondi la tendina svanisce e lascia l'app. Prima che il video parta la
tendina e' un foglio bianco e vuoto: cosi' non si vede nessun pezzo di app
disegnarsi mentre Streamlit si avvia. Sotto, l'app intanto carica.

Mentre la tendina e' a schermo l'app resta invisibile: :func:`bootstrap` va
chiamata come prima istruzione Streamlit dopo ``st.set_page_config``, cosi' il
CSS che la nasconde viaggia nel primo frammento che il browser riceve e non si
vede l'interfaccia disegnarsi sotto l'intro.

Tutto e' HTML e CSS: nessun JavaScript, nessuna immagine, nessuna richiesta di
rete. L'intro pesa meno di 6 kB e non rallenta l'avvio.
"""

from __future__ import annotations

import streamlit as st

SESSION_KEY = "intro_mostrata"

#: Secondi dopo i quali la tendina ha finito di sparire.
DURATA_SECONDI = 5.9

#: Secondo in cui comincia la dissolvenza finale.
INIZIO_DISSOLVENZA = 5.0

_PAROLA = "BIVACCHI"
_INIZIO_LETTERE = 2.6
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
  background: #FFFFFF;
  pointer-events: none;
  visibility: visible;
  animation: biv-esci 0.9s ease-in __DISSOLVENZA__s forwards;
}
.biv-intro__stage {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  animation: biv-ingrandisci 1s ease-in __DISSOLVENZA__s forwards;
}
.biv-intro__mark {
  width: clamp(150px, 18vw, 210px);
  height: clamp(150px, 18vw, 210px);
  display: block;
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
  animation: biv-appari 0.85s ease-out 3.5s both;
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
.biv-el {
  transform-box: fill-box;
  transform-origin: center;
  opacity: 0;
  animation-fill-mode: both;
}
.biv-el--sfondo { animation: biv-pop 0.7s ease-out 0.5s both; }
.biv-el--sole { animation: biv-scendi 1s cubic-bezier(0.2, 0.9, 0.3, 1.3) 0.85s both; }
.biv-el--montagne { animation: biv-sali 1s cubic-bezier(0.2, 0.8, 0.3, 1) 1.15s both; }
.biv-el--neve { animation: biv-appari 0.7s ease-out 1.75s both; }
.biv-el--neve2 { animation-delay: 1.95s; }
.biv-el--davanti1 { animation: biv-sali 0.95s cubic-bezier(0.2, 0.8, 0.3, 1) 1.45s both; }
.biv-el--davanti2 { animation: biv-sali 0.95s cubic-bezier(0.2, 0.8, 0.3, 1) 1.7s both; }
.biv-el--baita {
  transform-origin: 50% 100%;
  animation: biv-pop-basso 0.9s cubic-bezier(0.2, 0.9, 0.3, 1.2) 2.05s both;
}
.biv-el--tetto {
  opacity: 1;
  stroke-dasharray: 60;
  stroke-dashoffset: 60;
  animation: biv-disegna 0.75s ease-out 2.4s both;
}
.biv-el--porta { animation: biv-pop 0.55s ease-out 2.75s both; }
@keyframes biv-pop {
  from { opacity: 0; transform: scale(0.6); }
  to { opacity: 1; transform: scale(1); }
}
@keyframes biv-pop-basso {
  from { opacity: 0; transform: scale(0.3); }
  to { opacity: 1; transform: scale(1); }
}
@keyframes biv-scendi {
  from { opacity: 0; transform: translateY(-16px) scale(0.4); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}
@keyframes biv-sali {
  from { opacity: 0; transform: translateY(14px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes biv-appari {
  from { opacity: 0; }
  to { opacity: 1; }
}
@keyframes biv-su {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes biv-disegna {
  from { stroke-dashoffset: 60; }
  to { stroke-dashoffset: 0; }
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
  <circle class="biv-el biv-el--sfondo" cx="56" cy="56" r="53" fill="#F4F3E9" stroke="#BCCBB8" stroke-width="3"/>
  <circle class="biv-el biv-el--sole" cx="83" cy="26" r="8" fill="#D38B3C"/>
  <path class="biv-el biv-el--montagne" d="m12 81 30-42 19 24 14-18 25 36Z" fill="#78945B"/>
  <path class="biv-el biv-el--neve" d="m42 39 9 13-9-4-8 10Z" fill="#F4F3E9"/>
  <path class="biv-el biv-el--neve biv-el--neve2" d="m75 45 8 12-8-3-7 9Z" fill="#F4F3E9"/>
  <path class="biv-el biv-el--davanti1" d="m21 83 21-29 21 29Z" fill="#356B4B"/>
  <path class="biv-el biv-el--davanti2" d="m60 84 15-23 19 23Z" fill="#2D5940"/>
  <path class="biv-el biv-el--baita" d="M40 80V65l15-11 16 11v15Z" fill="#D38B3C" stroke="#704C2D" stroke-width="3" stroke-linejoin="round"/>
  <path class="biv-el biv-el--tetto" d="m37 66 18-14 19 14" fill="none" stroke="#704C2D" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
  <rect class="biv-el biv-el--porta" x="52" y="68" width="8" height="12" rx="1" fill="#F4F3E9"/>
</svg>
"""


def _lettere() -> str:
    """Le lettere del nome, ognuna con il suo ritardo."""
    return "".join(
        f'<span style="animation-delay:{_INIZIO_LETTERE + i * _PASSO_LETTERE:.2f}s">{lettera}</span>'
        for i, lettera in enumerate(_PAROLA)
    )


def intro_html() -> str:
    """Restituisce l'HTML e il CSS dell'intro animata (nessun JavaScript)."""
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
    """Nasconde l'app e mostra l'intro, una sola volta per sessione.

    Va chiamata come prima istruzione Streamlit dopo ``st.set_page_config``,
    prima di qualsiasi import pesante o lettura dal database: il CSS che copre
    l'app deve arrivare al browser nel primo frammento, altrimenti per un
    istante si vedono le schermate dell'app sovrapporsi alla tendina.
    """
    if st.session_state.get(SESSION_KEY):
        return
    st.session_state[SESSION_KEY] = True
    st.markdown(intro_html(), unsafe_allow_html=True)
