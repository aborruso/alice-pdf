# Aggiornamento dipendenze → alice-pdf 0.2.0

Stato: **piano proposto, non eseguito**. Attendo conferma prima di partire.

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

## Fase 1 — Upgrade a basso rischio (nessun major)
- [ ] Alzare i floor di pymupdf, pillow, boto3, pdfplumber, lxml, pyyaml agli ultimi stabili
- [ ] `uv pip install -e . --upgrade` → verify: `pytest` verde, estrazione reale su `sample/*.pdf` con engine camelot identica a prima

## Fase 2 — pandas 3.0 (major)
- [ ] Aggiornare pandas, verificare copy-on-write e cambi su dtype stringa
- [ ] verify: `pytest` verde + confronto byte-a-byte dei CSV prodotti su `sample/` prima/dopo
  Rischio basso: il codice usa solo `DataFrame(...)`, `concat`, `to_csv`, nessuna API deprecata (`applymap`, `append`, `inplace`).

## Fase 3 — camelot-py 2.0 (major)
- [ ] Leggere il changelog 2.0, verificare firma di `camelot.read_pdf(flavor=...)` usata in `camelot_extractor.py:199`
- [ ] verify: estrazione lattice e stream su `sample/` con output invariato

## Fase 4 — mistralai 2.x (major, rischio più alto)
- [ ] Verificare nel SDK 2.x: `Mistral(api_key, timeout_ms=, retry_config=)`, `client.chat.complete()`, `client.ocr.process()`
      (usati in `extractor.py:127,212,286` e `mistral_ocr_extractor.py:152,158`)
- [ ] Adeguare le chiamate se le firme sono cambiate
- [ ] verify: test unitari con mock verdi + una estrazione reale con `--engine mistral` e una con `--engine mistral-ocr`

## Fase 5 — Piattaforma e rilascio
- [ ] `requires-python = ">=3.11"`, classifiers aggiornati (via 3.9/3.10, aggiungere 3.13)
- [ ] Aggiornare README/CLAUDE.md/docs con il nuovo requisito Python
- [ ] Aggiornare `LOG.md`
- [ ] Commit `feat!: ...` / `BREAKING:` → release **0.2.0**
- [ ] verify: install pulita in venv 3.11 e 3.13, `alice-pdf --version` + estrazione end-to-end

## Domande aperte
1. Ok alzare il minimo a Python 3.11? Alternativa: restare su >=3.9 e aggiornare solo dove il vincolo lo consente (niente pandas 3, niente mistralai 2, niente camelot 2) — molto meno valore.
2. Committo io il lavoro mistral-ocr in corso o lo gestisci tu prima?
3. ~~Chiavi API per i test reali?~~ RISOLTA: `MISTRAL_API_KEY` nel `.env` funziona. Resta da capire se c'è modo di testare Textract per davvero.
4. La versione target è 0.2.0 o preferisci 1.0.0 dato il salto di requisito Python?
