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
- Pannello dei canali: mostra/nascondi, oppure l'icona del mirino per isolarne uno.
- **Canali collaterali**: quando si guarda un solo canale compare un pannello con i suoi luò
  (longitudinale e trasversale). I luò corrono dentro il corpo: accendendoli la pelle diventa
  semitrasparente da sola e il canale principale diventa nero. Il pannello mostra anche il testo classico.
- Viste rapide (davanti, dietro, lati) e pelle trasparente.
- Scheda del punto con il punto precedente e successivo del canale.
- Link diretto a un punto: `…/index.html#ST36` (o `#ST36_L` / `#ST36_R` per scegliere il lato).

## Canali collaterali

Convenzione dei colori, dal più superficiale al più profondo:

| Canale | Colore |
|---|---|
| principale (quando si mostrano i collaterali) | nero |
| tendino-muscolari (jīng jīn) | verde — *non ancora disponibili* |
| luò trasversale | azzurro |
| luò longitudinale | blu |
| divergenti (jīng bié) | rosso — *non ancora disponibili* |

I percorsi dei 15 luò sono in `data/collaterals.json`, generato da `tools/build_collaterals.py`
(`python -I tools/build_collaterals.py`). Seguono il *Língshū* (靈樞), cap. 10 «Jīngmài»:
il testo dice dove vanno i luò, non a che profondità, quindi la geometria è un'interpretazione.
Corrono qualche millimetro sotto la pelle lungo il canale e raggiungono gli organi nominati dal testo
(cuore, lingua, occhi, stomaco e intestino, testicoli, gola, colonna lombare), presi dal livello
degli organi di Acu361. Il luò trasversale va dal punto luò al punto yuán del canale accoppiato.
Vanno verificati da chi conosce la materia.

I punti di altri canali toccati da un luò acceso (il punto yuán del trasversale e i punti su cui è ancorato
il longitudinale, elencati in `contacts`) restano visibili e selezionabili senza uscire dal canale in vista.

## Struttura

```
index.html        pagina
style.css         aspetto
app.js            visore 3D (three.js da CDN), ricerca, lingue
tools/            script di servizio (testi classici da Wikisource, percorsi dei luò)
lang/             traduzioni (un file per lingua)
  index.json      elenco delle lingue disponibili
  it.json, en.json
data/             dati Acu361 (CC BY-SA 4.0) — non modificati, più collaterals.json
  points.json     posizioni dei 670 punti
  meridians.json  linee dei 14 canali
  skin.glb        superficie del corpo
  garment.glb     telo sul bacino
  collaterals.json  percorsi dei 15 luò (derivato, CC BY-SA 4.0)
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
- Percorsi dei luò (`data/collaterals.json`): ricostruiti per questo atlante dal *Língshū*, cap. 10
  (testo di pubblico dominio, [Wikisource](https://zh.wikisource.org/wiki/%E9%BB%83%E5%B8%9D%E5%85%A7%E7%B6%93/%E9%9D%88%E6%A8%9E%E7%AC%AC%E4%B8%89%E5%8D%B7)),
  sulla pelle e sugli organi del modello Acu361: dato derivato, quindi anch'esso CC BY-SA 4.0.
- Codici e nomenclatura dei punti: *WHO Standard Acupuncture Point Locations in the Western Pacific Region* (2008).
- [three.js](https://threejs.org), MIT.

Strumento di studio e consultazione: non sostituisce la formazione né il giudizio di un professionista.
