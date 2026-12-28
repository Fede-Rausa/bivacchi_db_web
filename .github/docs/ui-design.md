# Interfaccia — Bivacchi Dashboard

Stack: Streamlit e Supabase. La navigazione presenta, in ordine, home, Mappa,
Explorer bivacchi, Dati e Inserisci/Modifica. `app.py` resta l'entry point
Streamlit e corrisponde alla home (0-app).

## Home

La home mostra i conteggi sintetici di bivacchi, parcheggi e accessori, e
descrive le sezioni accessibili dalla navigazione Streamlit.

## Pagina Mappa (pubblica)

- Mappa interattiva Folium con bivacchi e parcheggi distinti e pannello di
  dettaglio per la selezione.
- Provider selezionabili: OpenStreetMap, CARTO Voyager, OpenTopoMap ed Esri
  World Imagery. CARTO Voyager richiede `CARTO_API_KEY`; mostrare attribuzione
  e rispettare i termini d'uso dei provider.
- Filtri in sidebar: ricerca per nome, stufa, intervallo quota e filtro
  opzionale per accessori (toggle, categorie e ricerca nome). Un toggle
  separato, inizialmente disattivato, nasconde/mostra i marker dei parcheggi.
  Quando i parcheggi sono visibili, un secondo toggle mostra linee arancioni
  per i soli collegamenti registrati in `bivacco_parcheggio`; l'hover riporta
  nomi, distanza e tempo di percorrenza salvati.
- L'hover dei marker bivacco mostra nome, quota, presenza stufa, parcheggi
  collegati e numero di accessori registrati.
- L'indicazione per selezionare un marker è una caption sotto la mappa, non un
  banner d'errore blu accanto.
- Il dettaglio mostra coordinate in WGS84 decimale, DMM e DMS, quota,
  accessori, parcheggi collegati e link a Google Maps.

## Pagina Dati (pubblica)

- Cinque toggle controllano KPI, quote, distribuzione accessori, tabelle e
  statistiche di distanza/tempo dei parcheggi.
  KPI, quote, distribuzione accessori e statistiche sono spente all'apertura;
  l'esplorazione tabelle è attiva e resta l'ultimo toggle.
- Il toggle delle statistiche di distanza/tempo è spento all'apertura; mostra
  minimo, massimo, media, mediana e boxplot per i collegamenti registrati.
- KPI per bivacchi, parcheggi, accessori, quota media e stufa.
- Visualizzazioni di quota e distribuzione degli accessori per categoria e
  bivacco.
- Esplorazione ed esportazione CSV delle tabelle `bivacchi`, `parcheggi`,
  `oggetti` (etichettata “Accessori”) e `bivacco_parcheggio`.
- Le tabelle con latitudine e longitudine mostrano anche WGS84, DMM e DMS,
  calcolati dai valori decimali memorizzati.

## Pagina Explorer bivacchi (pubblica)

- Barra di ricerca per nome/località e selezione del bivacco.
- Scheda del singolo bivacco con KPI, descrizione, link e tab per accessori,
  parcheggi collegati e coordinate.
- Evidenziare gli accessori dimostrativi come non verificati.

## Pagina Inserisci/Modifica (protetta)

Protetta da una password letta da `st.secrets` o dall'ambiente.

- Bivacchi: crea, modifica ed elimina; consenti di collegare parcheggi
  esistenti.
- Parcheggi: crea, modifica ed elimina.
- Accessori: scegli il bivacco e gestisci gli accessori associati; la tabella
  mantenuta nello schema Supabase si chiama `oggetti`.
- Valida campi obbligatori e coordinate prima delle scritture.
- Invalida le cache pertinenti dopo ogni scrittura.
- Aggiorna la tabella ponte `bivacco_parcheggio` quando cambiano i parcheggi
  collegati.

## Coordinate

Le coordinate vengono memorizzate in WGS84 come latitudine e longitudine
decimali. L'interfaccia calcola e mostra automaticamente anche il formato
gradi/minuti decimali (DMM) e gradi/minuti/secondi (DMS); non sono codifiche
salvate nel database.

## Tema e logo

Il tema usa colori ispirati a boschi e montagne, superfici chiare e scure,
caratteri sans-serif per il testo e serif per i titoli. Il logo vettoriale
compare nella sidebar e nell'intestazione dell'app.

## Struttura

```text
app.py
pages/
  1_Mappa.py
  2_Explorer_Bivacco.py
  3_Dati.py
  4_Inserisci_Modifica.py
assets/
  bivacchi-logo.svg
  bivacchi-mark.svg
db/
  supabase_client.py
  queries.py
  filters.py
  geo.py
  map_view.py
.streamlit/
  config.toml
  secrets.toml  # locale, non committato
```
