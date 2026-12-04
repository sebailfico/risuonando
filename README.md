# Atlante 3D dei punti

Atlante 3D **gratuito e open source** dei 361 punti standard (670 con i due lati) e dei 14 canali.
Funziona nel browser, anche su telefono, senza installare niente e senza passaggi di compilazione:
è una pagina statica (`index.html`) pubblicabile così com'è su GitHub Pages.

*Free, open-source 3D atlas of the 361 standard acupoints and 14 meridians. Static site, no build step, multilingual.*

## Funzioni

- Corpo 3D da ruotare, ingrandire e spostare (mouse o dita).
- Punti e linee dei 14 canali, colorati per canale; tocca un punto per aprirne la scheda.
- **Ricerca compatta**: l'icona 🔍 si espande solo quando la tocchi (oppure premi `/` o `Ctrl+K`).
  Accetta codici (`st18`, `ST 36`, `gb20`), sigle della lingua scelta (in italiano `S36`, `IC4`, `MC6`, `DM20`…),
  nomi in pinyin (`zusanli`) o caratteri cinesi (`足三里`). Scrivere solo la sigla (`st`, `vb`) mostra il canale intero.
- Pannello dei canali: mostra/nascondi, oppure "solo" per isolarne uno.
- Viste rapide (davanti, dietro, lati) e pelle trasparente.
- Scheda del punto con il punto precedente e successivo del canale.
- Link diretto a un punto: `…/index.html#ST36` (o `#ST36_L` / `#ST36_R` per scegliere il lato).

## Struttura

```
index.html        pagina
style.css         aspetto
app.js            visore 3D (three.js da CDN), ricerca, lingue
tools/            script di servizio (download dei testi classici da Wikisource)
lang/             traduzioni (un file per lingua)
  index.json      elenco delle lingue disponibili
  it.json, en.json
data/             dati Acu361 (CC BY-SA 4.0) — non modificati
  points.json     posizioni dei 670 punti
  meridians.json  linee dei 14 canali
  skin.glb        superficie del corpo
  garment.glb     telo sul bacino
```

## Aggiungere una lingua

1. Copia `lang/en.json` in `lang/<codice>.json` (es. `lang/de.json`) e traduci i testi.
2. Aggiungi la lingua a `lang/index.json`:
   ```json
   { "code": "de", "name": "Deutsch" }
   ```

Fatto: compare nel menu delle lingue. La lingua predefinita è l'italiano (`DEFAULT_LANG` in `app.js`); il sito ricorda l'ultima lingua scelta.

Ogni file di lingua ha tre parti:

| Parte | Contenuto |
|---|---|
| `ui` | testi dell'interfaccia; `{n}` viene sostituito da un numero |
| `meridians` | per ogni canale (codice WHO): `name`, `abbr` (sigla mostrata accanto al codice e usata nella ricerca) e, se servono, `aliases` (altre sigle cercabili) |
| `points` | facoltativo: testi per punto, per codice WHO |

Esempio della parte `points` (tutti i campi sono facoltativi):

```json
"points": {
  "ST36": {
    "name": "nome tradotto del punto",
    "location": "descrizione della localizzazione",
    "notes": "note libere"
  }
}
```

Il nome tradotto viene mostrato nella scheda e si può cercare. Se scrivi le localizzazioni,
usa parole tue: il testo dello standard WHO è protetto da copyright.

Nei testi dei punti, un codice WHO tra graffe diventa un rimando cliccabile, mostrato con la sigla
della lingua scelta: `"1 cun sotto {LU2}"` appare in italiano come «1 cun sotto **P2**» e porta a quel punto.

Le localizzazioni presenti sono descrizioni scritte per questo atlante seguendo le localizzazioni
standard dell'OMS (2008), con parole proprie. Per ora coprono il canale del Polmone; vanno verificate su un atlante di riferimento.

## Provarlo sul computer

Il sito carica i file con `fetch`, quindi va aperto tramite un piccolo server, non con doppio clic:

```
python -m http.server 8000
```

poi apri <http://localhost:8000>.

## Pubblicarlo su GitHub Pages

1. Crea un repository su GitHub e carica tutti i file di questa cartella.
2. Nel repository: **Settings → Pages → Build and deployment → Source: Deploy from a branch**, ramo `main`, cartella `/ (root)`.
3. Dopo un minuto il sito è online su `https://<utente>.github.io/<repository>/`.

## Crediti e licenze

- **Codice del sito** (`index.html`, `style.css`, `app.js`, `lang/`): MIT, vedi [LICENSE](LICENSE).
- **Dati** (`data/`): da [Acu361](https://github.com/Elwyn921/Acu361) versione 1.0.1, Human Motion & Molecular Health Lab, Purdue University,
  DOI [10.5281/zenodo.24448101](https://doi.org/10.5281/zenodo.24448101), licenza **CC BY-SA 4.0** ([data/LICENSE](data/LICENSE)). Chi li modifica e li ridistribuisce deve mantenere la stessa licenza e citare la fonte.
  Dettagli e modifiche al modello: [data/ATTRIBUTIONS.md](data/ATTRIBUTIONS.md).
- Modello del corpo: "Z-Anatomy - The libre 3D atlas of anatomy - CC-BY-SA 4.0";
  "BodyParts3D - The Database Center for Life Science - CC-BY-SA 2.1 Japan".
- Colori dei canali: dalla palette di Acu361 (MIT, [data/LICENSE-CODE-Acu361](data/LICENSE-CODE-Acu361)).
- Codici e nomenclatura dei punti: *WHO Standard Acupuncture Point Locations in the Western Pacific Region* (2008).
- [three.js](https://threejs.org), MIT.

Strumento di studio e consultazione: non sostituisce la formazione né il giudizio di un professionista.
