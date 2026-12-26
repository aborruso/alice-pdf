# Changelog

## 2026-12-26

- Release 0.4.0: su PyPI. Note su GitHub in bozza, tag `v0.4.0` da creare alla pubblicazione
- `tagged` avvisa quando una cella è nella colonna sbagliata: confronta i tag con i bordi verticali della pagina, riga per riga. In `--json` i campi `misplaced_cells` e `unchecked_pages`. I CSV non cambiano
  - PDF MUR: 10 celle segnalate, tutte vere; `sample/_05112025153637.pdf`: 8, le due righe note
  - Prova su altri 90 PDF taggati, 431 tabelle: segnalazioni in 8 PDF, controllate a campione e vere. I primi falsi allarmi, dovuti a grafici e mappe, ora diventano «non controllato»
- Release 0.3.0: pubblicata su PyPI, tag `v0.3.0` e release GitHub. File su PyPI identici a quelli provati (SHA-256)
- Documentazione: `mistral-ocr` usa `mistral-ocr-latest`, oggi OCR 4.1 e non OCR 3; prezzi aggiornati dai listini (4 USD ogni 1000 pagine, Textract 15), nell'help l'ordine di grandezza dei costi
- Confronto su 4 pagine difficili del PDF MUR, 109 righe, riferimento i tag: pdfplumber 105, `mistral-ocr` 105, textract 104, camelot 93
- **Fix dati persi**: con textract, in una pagina con più tabelle ogni CSV mescolava le celle di tutte, e le righe di una coprivano quelle dell'altra. Trovato provando `mistral-ocr` e `textract` contro le API vere su 4 pagine del PDF MUR; entrambi i motori funzionano
- camelot non unisce più alla riga successiva le righe con 1 o 2 celle piene: lo fa solo con `--camelot-join-rows`. Il comportamento, attivo dal 2025-11-27, fondeva righe vere: sul PDF MUR 2503 righe invece di 2625 (nel PDF sono 2690)
- CLI utilizzabile da un agente con il solo `--help` (cambiamenti non retrocompatibili, prossima versione 0.3.0)
  - Help riscritto a mano in `alice_pdf/cli.py`; test del contratto in `tests/test_cli_contract.py`
  - `--json`; su stdout solo il risultato, avanzamento ed errori su stderr
  - Uscita 0 riuscito, 1 errore o pagine fallite, 2 uso non valido. Prima 401 su tutte le pagine dava 0
  - Senza `--engine` si usa sempre camelot: `MISTRAL_API_KEY` in ambiente non fa più passare a Mistral
  - `--no-resume` cancella solo i CSV del PDF in lavorazione, con tutti i motori. Prima `mistral-ocr` cancellava tutti i CSV della cartella e gli altri nessuno
  - Prova di accettazione con agenti nuovi: compito riuscito al primo tentativo, help corretto sui punti che hanno segnalato
  - camelot avvisa quando unisce righe con 1 o 2 celle piene alla successiva (comportamento presente dal 2025-11-27, finora silenzioso)
- **Fix dati persi**: camelot salvava solo la prima tabella di ogni pagina, dichiarandole tutte. Chi ha estratto PDF con più tabelle per pagina deve rifare l'estrazione con `--no-resume`
- Fix: mistral e textract cancellavano un CSV dell'ultima pagina fatta anche se non era fra quelle richieste, e di una pagina con più tabelle ne toglievano una sola
- Nuovo motore `--engine tagged` (issue #1): legge le tabelle dalla struttura dei PDF taggati, un CSV per tabella logica
  - `alice_pdf/tagged_extractor.py`, nessuna dipendenza nuova; gestisce `RowSpan`/`ColSpan`, `RoleMap`, header su più livelli, tabelle annidate, righe di lunghezza diversa
  - Verifica sul PDF MUR della issue: 2690 righe più header, identiche a `pdfinfo -struct-text` a meno degli spazi, in 12 s
  - PDF di test generati con LibreOffice, Typst e a mano (`tests/fixtures/tagged/build.py`)
  - Gli altri motori avvisano, prima di estrarre, se il PDF ha tabelle taggate; il motore scelto non cambia
  - Limite: le righe spezzate da un cambio pagina restano spezzate

## 2026-08-19

- Release 0.2.0: merge in `main`, tag `v0.2.0`, release GitHub pubblicata. **Upload su PyPI ancora da fare a mano**: `.venv/bin/python -m twine upload dist/alice_pdf-0.2.0*`
- Checklist di rilascio corretta in `AGENTS.md`: `rm -rf dist build *.egg-info` in zsh non pulisce niente (un glob senza corrispondenze aborta il comando), e `twine upload dist/*` tenta di ricaricare le release precedenti rimaste in `dist/`
- README riscritto sui punti rimasti indietro: quinto motore `mistral-ocr` con le sue opzioni, sezione "How it works" che sotto il titolo "Camelot engine (default)" descriveva in realtà il motore Mistral, `.env` documentato come dipendente da `uv run` quando dipende solo dalla directory corrente, e pdfplumber dato per funzionante sui PDF scansionati (legge il layer di testo, non fa OCR)
- Fix: `--pages` oltre l'ultima pagina non fa più crashare camelot con `IndexError`
  - Le pagine inesistenti vengono scartate con un warning; se non ne resta nessuna, errore esplicito invece dell'eccezione della libreria
- Fix parser Mistral OCR
  - Header multilivello: `pd.read_html(header=0)` leggeva solo la prima riga di `<thead>`, così il secondo livello finiva come prima riga di dati. Ora le righe di `<thead>` vengono contate e l'header MultiIndex appiattito (`Higher Education - KA 1`)
  - `--table-format markdown` era rotto da sempre: usava `pd.compat.StringIO`, rimosso in pandas 1.0, quindi ogni tabella finiva nell'except e usciva vuota. Scritto un parser markdown vero, con forward-fill delle celle lasciate vuote dal colspan e fusione del secondo livello di header
  - Aggiunti 6 test sui parser (`tests/test_mistral_ocr_extractor.py`)
- Fix: `--engine camelot` esplicito non viene più scavalcato dall'auto-switch a Mistral
  - Il default di `--engine` era `"camelot"`, indistinguibile dalla scelta esplicita: con `MISTRAL_API_KEY` in ambiente ogni estrazione finiva su Mistral (a pagamento) anche chiedendo esplicitamente Camelot, e il messaggio suggeriva proprio il flag che non funzionava
  - Ora il default è `None` e viene risolto a `camelot` dopo il controllo; test di regressione verificato rosso senza il fix
- Aggiornamento dipendenze → 0.2.0 (breaking: **Python ≥3.11**)
  - pandas 2.x → **3.0.5** (impone Python ≥3.11), pymupdf 1.26 → **1.28.2**, pillow → **12.3.0**, boto3 → **1.43.74**, pdfplumber → **0.11.10**, lxml → **6.1.2**, pytest → **9.1.1**
  - mistralai 1.x → **2.9.3**: il pacchetto è ora un namespace, import migrato `mistralai` → `mistralai.client` e `mistralai.utils.retries` → `mistralai.client.utils.retries`. `chat.complete()`, `ocr.process()`, `timeout_ms` e `retry_config` restano invariati
  - `import fitz` → `import pymupdf` (l'alias `fitz` è deprecato in pymupdf 1.28)
  - camelot-py 1.0.9 → **2.0.0**: su `sample/test.pdf` recupera la riga di header che la 1.0.9 perdeva (40 righe / 560 celle piene contro 39 / 466); su `sample/test_01.pdf`, che è una scansione, restituisce 0 tabelle invece della tabella fantasma di sole celle vuote della 1.0.9. Un pin `<2.0` messo in un primo momento è stato rimosso: nasceva dal confronto fra due CSV entrambi vuoti
  - Verifica: 54/54 test verdi (aggiunti 2 test sul branch `--api-key`), install e estrazione verificate su Python 3.12 e 3.13, `uv.lock` rigenerato, `--engine mistral` (Pixtral) provato contro l'API reale con l'SDK 2.x
  - Verifica precedente: 41/41 test verdi + output CSV reali identici alla baseline pre-upgrade su camelot e pdfplumber (mistral-ocr differisce solo per la non determinatezza dell'API)

## 2026-08-19

- Nuovo motore `mistral-ocr` (Mistral OCR 3, endpoint `/v1/ocr`)
  - `alice_pdf/mistral_ocr_extractor.py`, opzioni CLI `--table-format {html,markdown}`, `--extract-header`, `--extract-footer`
  - Aggiunta dipendenza `lxml` per il parsing delle tabelle HTML
  - Documentazione aggiornata: `docs/best-practices.md`, `CLAUDE.md`
- Fix validazione CLI: `--api-key` è condivisa da `mistral` e `mistral-ocr`, non più trattata come esclusiva di un solo motore
  - Prima `--engine mistral --api-key ...` falliva con "only compatible with --engine mistral-ocr" (12 test rossi)
- Test: 41/41 verdi

## 2025-12-03

- Release 0.1.3
  - Textract: ottimizzazioni performance massime
  - Fix version CLI dinamica da __version__
- Release 0.1.2
  - Fix dependency resolution e test suite
- Fix dependency resolution: requires-python >=3.9 (era >=3.8)
  - Risolve conflitto pdfplumber/camelot-py con pdfminer-six
  - Rimosso Python 3.8 da classifiers pyproject.toml
- Fix test suite: 41/41 test passano
  - Mock MISTRAL_API_KEY env var in test camelot/pdfplumber per evitare auto-switch engine
  - Risolve fallimenti test_cli_camelot_stream_routes, test_cli_camelot_lattice_default, test_cli_pdfplumber_strip_text_toggle
- Textract: rimosso `FORMS` da `FeatureTypes` (ora solo `TABLES`) per ridurre il costo a ~0,015 USD/pagina; aggiornato README con nota sui costi
- Textract: ottimizzazione performance (riduzione 70-90% tempo totale, 20-40% riduzione timeout)
  - Client condiviso globale con cache per riutilizzo connessioni
  - Connection pool aumentato a 50 (era 10) per ridurre latency
  - Timeout ottimizzati: connect 5s, read 60s
  - Elaborazione parallela pagine con ThreadPoolExecutor (max_workers=5)
  - Rispetta limite Textract ~10 req/sec, costo invariato
  - Rimosso forcing 300 DPI: ora rispetta DPI richiesto (default 150, raccomandato 150-200)
  - PNG più leggeri, upload più veloci, meno rischio timeout
  - Warning per PDF >120 pagine: raccomanda async API (implementazione futura)

## 2025-11-30

- Release 0.1.1
  - Pubblicata su PyPI
  - Aggiunto alias CLI `--mistral-api-key` per passare la chiave Mistral
  - Documentazione: installazione diretta da PyPI (pip/uv), quick upgrade commands
  - Aggiunta checklist di rilascio in `AGENTS.md`; `.venv` ignorata nel `.gitignore`

## 2025-11-27

- Fix errore "columns passed, passed data had X columns"
  - Aggiunto padding automatico per righe con meno colonne (riempite con stringhe vuote)
  - Aggiunto trimming per righe con più colonne (colonne extra scartate)
  - Warning quando righe vengono modificate per match con header
  - Risolve crash quando API Mistral restituisce JSON con righe incomplete
- Creato schema `sample/canoni_schema.yaml` per tabelle canoni locazione
  - Schema corregge problema € symbol in colonna sbagliata
  - Note critiche guidano API per corretta interpretazione IMPORTO
  - Estrazione 100% accurata con schema vs errori senza
- Creato `docs/best-practices.md` con guida completa (in inglese)
  - Quando usare ciascun motore (Mistral/Textract/Camelot)
  - Come scrivere schema YAML efficaci
  - Troubleshooting problemi comuni
  - Workflow raccomandato per progetti reali
  - Esempi pratici e ottimizzazioni performance/costi

## 2025-11-26

- Aggiunta funzione `merge_wrapped_rows()` per unire righe spezzate in output Camelot
  - Rileva righe con pochi valori non-vuoti (wrapped text)
  - Le unisce alla riga seguente concatenando valori
  - Risolve problema indirizzi multi-riga estratti come righe separate
- Aggiunta opzione `--engine {mistral,textract,camelot}` per scegliere motore di estrazione
- Implementato supporto Camelot per PDF nativi (non scansioni)
- Aggiunta opzione `--camelot-flavor {lattice,stream}` per modalità estrazione
- Fix gestione colonne duplicate in Camelot merge
- Aggiunta opzione `--engine {mistral,textract}` per scegliere motore di estrazione
- Implementato supporto AWS Textract come motore alternativo
- Aggiunta validazione opzioni engine-specific (incompatibilità tra opzioni Mistral e Textract)
- Standardizzato env var: `api_key` → `MISTRAL_API_KEY` in `.env`
- Aggiunto template credenziali AWS in `.env`
- Fix bug chiusura documento PDF in `textract_extractor.py`
- Aggiornato README con esempi dual-engine
- Pulizia script di test temporanei
