# `tagged`: avviso sulle celle nella colonna sbagliata

Stato: **avviso chiuso**, unito in `main` il 2026-12-26 con la PR #6. Dettagli in `openspec/changes/archive/2026-12-26-add-tagged-column-check/`.

- [x] Controllo dei tag con la posizione, solo avviso → `tests/test_tagged_extractor.py`, prova su 92 PDF
- [x] Proposta OpenSpec archiviata il 2026-12-26
- [x] Versione 0.4.0 su PyPI (2026-12-26)
- [ ] Tag `v0.4.0` e pubblicazione delle note su GitHub, ora in bozza
- [ ] Opzione per spostare le celle segnalate nella colonna giusta
- [ ] Ricomporre le righe spezzate da un cambio pagina: solo a richiesta. Sul PDF MUR sono almeno 27

# CLI utilizzabile da un agente con il solo `--help`

Stato: **chiuso**, unito in `main` il 2026-12-26 con le PR #3 e #4. Proposta approvata lo stesso giorno. Prove e scelte in `openspec/changes/archive/2026-12-26-update-cli-for-agents/`.

- [x] Verifica della CLI attuale → tabella in `proposal.md`
- [x] Fase 1, comportamento → `tests/test_cli_contract.py`; suite 119/119
- [x] Fase 2, help → esempi gratuiti eseguiti come scritti, quelli a pagamento no
- [x] Fase 3, prova di accettazione → 4 agenti nuovi in due giri, compito riuscito al primo tentativo
- [x] Fase 4, documentazione → `README.md`, `docs/best-practices.md`, `CLAUDE.md`, `LOG.md`
- [x] Provati `mistral-ocr` e `textract` contro le API vere il 2026-12-26, 4 pagine: funzionano, trovato e corretto un difetto di textract con più tabelle per pagina
- [ ] Provare `mistral` contro le API vere (a pagamento)
- [x] Proposte OpenSpec archiviate il 2026-12-26
- [x] Release 0.3.0: su PyPI, tag `v0.3.0` e release GitHub (2026-12-26)

## Domande aperte

- Nessuna. La fusione di righe in camelot è diventata un'opzione, `--camelot-join-rows` (2026-12-26, PR #4)

# Motore `tagged` (issue #1)

Stato: **chiuso**, unito in `main` il 2026-12-26 con la PR #2. Proposta approvata lo stesso giorno. Dettagli e scelte in `openspec/changes/archive/2026-12-26-add-tagged-engine/` (`proposal.md`, `design.md`, `tasks.md`).

- [x] Fattibilità → verificata il 2026-12-26: prototipo della issue sul PDF MUR, 2691 righe × 4 celle in 10 s; baseline 54/54 test verdi
- [x] Fase 1, PDF di test → `tests/fixtures/tagged/`, controllati con `pdfinfo -struct-text`
- [x] Fase 2, motore e CLI → `tests/test_tagged_extractor.py`, test rossi e poi verdi
- [x] Fase 3, controlli → PDF MUR con 2690 righe più header, uguale a `pdfinfo`; suite 74/74
- [x] Fase 4, documentazione → `README.md`, `docs/best-practices.md`, `CLAUDE.md`, `LOG.md`
- [x] Fase 5, avviso negli altri motori → `has_tagged_tables()` in `alice_pdf/tagged_extractor.py`, con test
- [x] Proposta OpenSpec archiviata il 2026-12-26

## Rimandati

- Ricomporre le righe spezzate da un cambio pagina

# Aggiornamento dipendenze → alice-pdf 0.2.0

Stato: **chiuso**. Release 0.2.0 pubblicata (2026-08-19).

## Contesto rilevato

Installato oggi vs ultimo stabile su PyPI:

| Pacchetto | pin attuale | installato | ultimo stabile | requires-python ultimo |
|---|---|---|---|---|
| pymupdf | >=1.23.0 | 1.26.6 | 1.28.2 | >=3.10 |
| pillow | >=10.0.0 | 12.0.0 | 12.3.0 | >=3.10 |
| mistralai | >=1.0.0 | 1.10.0 | **2.9.3** (major) | >=3.10 |
| pandas | >=2.0.0 | 2.3.3 | **3.0.5** (major) | >=3.11 |
| camelot-py | >=1.0.9 | 1.0.9 | **2.0.0** (major) | >=3.10 |
| boto3 | >=1.26.0 | 1.41.5 | 1.43.74 | >=3.10 |
| pdfplumber | >=0.11.0 | 0.11.8 | 0.11.10 | >=3.8 |
| lxml | >=5.0.0 | 6.0.2 | 6.1.2 | >=3.8 |
| pyyaml | >=6.0.0 | 6.0.3 | 6.0.3 | >=3.8 |
| pytest | >=7.0.0 | — | 9.1.1 | >=3.10 |

Conseguenza: allineare tutto all'ultimo stabile **richiede `requires-python >=3.11`** (vincolo imposto da pandas 3.0). Oggi il progetto dichiara >=3.9.

Lavoro non committato in albero: `alice_pdf/mistral_ocr_extractor.py` (nuovo motore), modifiche a `cli.py`, `docs/best-practices.md`, `CLAUDE.md`, `pyproject.toml`, `openspec/changes/add-engine-benchmark/`.

## Fase 0 — Mettere in sicurezza il lavoro in corso ✅ FATTA (2026-08-19)
- [x] Baseline test: erano 12/41 rossi, causa `--api-key` duplicata nelle liste esclusive in `cli.py`. Fix applicato → **41/41 verdi**
- [x] Commit su branch `feat/mistral-ocr-engine`: `977445b` (motore + fix + docs + openspec), `96e222b` (sample/test_01.pdf)
- [x] Test reale `--engine mistral-ocr` su `sample/test_01.pdf`: HTTP 200, 37 righe estratte (camelot ne dava 19)
  Motivo: senza baseline pulita non si distingue una rottura da upgrade da un bug del codice nuovo.

## Fasi 1-5 — ✅ FATTE (2026-08-19), commit `dc41ddc` + `408adbf`

- [x] Minori: pymupdf 1.28.2, pillow 12.3.0, boto3 1.43.74, pdfplumber 0.11.10, lxml 6.1.2, pyyaml 6.0.3
- [x] pandas 3.0.5 — nessuna API rimossa in uso, output invariato
- [x] mistralai 2.9.3 — unica rottura: il pacchetto è un namespace, import migrato a `mistralai.client` e `mistralai.client.utils.retries`. `chat.complete`, `ocr.process`, `timeout_ms`, `retry_config` invariati. Provati per davvero contro l'API sia `--engine mistral` sia `--engine mistral-ocr`
- [x] `import fitz` → `import pymupdf` (alias deprecato in pymupdf 1.28), mock dei test allineati
- [x] `requires-python >=3.11`, classifiers 3.11/3.12/3.13, versione 0.2.0, `uv.lock` rigenerato
- [x] verify: 43/43 test verdi; output CSV reali byte-identici alla baseline su camelot e pdfplumber, su Python 3.12 e 3.13

### camelot 2.0.0 adottata (dopo una diagnosi sbagliata)

In un primo momento avevo pinnato `<2.0` credendo a una regressione: su `sample/test_01.pdf` la 2.0.0 trova 0 tabelle dove la 1.0.9 ne trovava una 38×17. Il confronto era viziato — **`test_01.pdf` è una scansione** (121 caratteri estraibili in tutta la pagina, la tabella è un'immagine) e il CSV della 1.0.9 conteneva **solo celle vuote**. La 2.0.0 che non restituisce nulla si comporta meglio.

Sui PDF nativi la 2.0.0 vince: su `test.pdf` e `2024_PATRIMONIO` recupera la riga di header persa dalla 1.0.9 (40 righe / 560 celle piene contro 39 / 466); su `2019` e `_05112025153637` è identica.

Lezione: una baseline va guardata dentro, non solo confrontata per md5. Due file vuoti sono byte-identici.

## Bug pre-esistenti emersi, NON corretti (fuori scope)

1. ~~`cli.py:201` — auto-switch che scavalca `--engine camelot` esplicito.~~ **RISOLTO** 2026-08-19: default di `--engine` portato a `None`, risolto a `camelot` dopo il controllo.
2. ~~`mistral-ocr` riemette il sotto-header come prima riga di dati.~~ **RISOLTO** 2026-08-19, insieme al parser markdown che era rotto da sempre (`pd.compat.StringIO`).
3. ~~`pdfplumber` non trova tabelle su `sample/test_01.pdf`.~~ **NON è un bug**: quel PDF è una scansione, non c'è testo da estrarre. Per quel file servono `mistral-ocr` o `textract`.

4. ~~`--pages` oltre l'ultima pagina fa crashare camelot con `IndexError`.~~ **RISOLTO** 2026-08-19: le pagine inesistenti vengono scartate con un warning, errore esplicito se non ne resta nessuna.

## Nota per le release notes di 0.2.0

Il commit `dc41ddc` motiva un pin `camelot-py<2.0` che il commit successivo rimuove, con la diagnosi rovesciata. Se le note di rilascio vengono generate dai messaggi di commit, quella frase va tolta a mano: la versione corretta della storia è in `LOG.md`.

## Rilascio 0.2.0 — da fare a mano (checklist in AGENTS.md)

- [x] build: superata, i pacchetti 0.2.0 sono su PyPI
- [x] upload: 0.2.0 presente su PyPI (verificato il 2026-12-26 su pypi.org)
- [x] merge, tag `v0.2.0` e GitHub Release: fatti il 2026-08-19

