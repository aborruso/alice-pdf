# Alice PDF
[![PyPI](https://img.shields.io/pypi/v/alice-pdf.svg)](https://pypi.org/project/alice-pdf/)

CLI tool to extract tables from PDFs using **Camelot** (default, free), **Mistral OCR**, **Mistral vision** (Pixtral), **AWS Textract**, **pdfplumber**, or the structure of **tagged PDFs**, and convert them to machine-readable CSV files.

Dedicated to Alice Corona e Marco Corona, and the entire onData community.

![](assets/images/alice-pdf.jpg)

## Features

- **Six extraction engines**: Camelot (free, local, native PDFs), Mistral OCR (scanned PDFs, multi-level headers), Mistral vision (schema-driven), AWS Textract (managed service), pdfplumber (free, local, tolerant of irregular borders), tagged (free, local, reads the tables declared in tagged PDFs)
- **Scanned PDFs need an OCR engine** (`mistral-ocr` or `textract`): Camelot and pdfplumber read the text layer and find nothing in a scan
- Extract tables from multi-page PDFs
- Support page selection (ranges or lists)
- Optional YAML schema for improved extraction accuracy (Mistral vision only)
- Multi-level table headers flattened into readable column names
- CSV output per page or merged into single file
- Configurable DPI and engine-specific options

## Installation

Prerequisites: Python 3.11+.

Recommended, with [`uv`](https://docs.astral.sh/uv/getting-started/installation/): it installs the command in its own environment, apart from your other Python packages.

```bash
uv tool install alice-pdf
```

Or with pip:

```bash
pip install alice-pdf
```

Upgrade to the latest release at any time:

```bash
uv tool upgrade alice-pdf
# or
pip install -U alice-pdf
```

## Requirements

**For Camelot engine:**

- Python 3.11+
- camelot-py library (included in install)
- Works with native PDFs (not scanned images)

**For Mistral OCR engine:**

- Python 3.11+
- Mistral API key (https://console.mistral.ai/)
- Uses the current Mistral OCR model (`mistral-ocr-latest`, OCR 4.1 in December 2026)
- [4 USD per 1000 pages](https://docs.mistral.ai/models/ocr-4-1), against [15 USD for Textract](https://aws.amazon.com/textract/pricing/) (December 2026)
- Handles scanned PDFs and multi-level headers

**For Mistral vision engine:**

- Python 3.11+
- Mistral API key (https://console.mistral.ai/)
- Use it when you need custom prompts or a YAML schema

**For pdfplumber engine:**

- Python 3.11+
- pdfplumber library (included in install)
- Works on native PDFs only: it reads the text layer, it does not OCR
- Handles complex table structures better than Camelot
- Free and local extraction

**For tagged engine:**

- Python 3.11+
- A tagged PDF whose tables are tagged too: `pdfinfo input.pdf | grep Tagged` tells if the PDF is tagged

**For Textract engine:**

- Python 3.11+
- AWS credentials with Textract permissions
- boto3 library (included in install)

## Usage

### Setup

**Camelot (default, no setup needed):**

No API key required! Just install and use.

**Mistral:**

Option 1 - Environment variables (recommended for `uv run`):
```bash
export MISTRAL_API_KEY="your-api-key"
```

Option 2 - CLI parameters (recommended for `uv tool install`):
```bash
alice-pdf input.pdf output/ --engine mistral --api-key "your-api-key"
# alias: --mistral-api-key
```

Option 3 - .env file (read from the directory you run the command in):
```bash
echo 'MISTRAL_API_KEY="your-api-key"' > .env
alice-pdf input.pdf output/ --engine mistral
```

Both Mistral engines accept the key the same way.

**Textract:**

Option 1 - Environment variables (recommended):
```bash
export AWS_ACCESS_KEY_ID="your-key-id"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_DEFAULT_REGION="eu-west-1"
```

Option 2 - CLI parameters:
```bash
alice-pdf input.pdf output/ --engine textract \
  --aws-region eu-west-1 \
  --aws-access-key-id "your-key-id" \
  --aws-secret-access-key "your-secret-key"
```

Costs: the Textract engine uses only `FeatureTypes=["TABLES"]`, which costs about 0.015 USD per page. The FORMS feature (about 0.050 USD per page) is not enabled.

**Note:** `.env` support is only available for the Mistral engines, and the file is looked up in the current working directory, whatever the install method. For Textract, always use environment variables or CLI parameters.

### Basic commands

```bash
# Extract with Camelot (default, free, no API)
alice-pdf input.pdf output/

# Extract with Mistral OCR (for scanned PDFs)
alice-pdf input.pdf output/ --engine mistral-ocr

# Mistral OCR with markdown tables and page headers
alice-pdf input.pdf output/ --engine mistral-ocr --table-format markdown --extract-header

# Extract with Mistral vision (custom prompts and YAML schemas)
alice-pdf input.pdf output/ --engine mistral

# Extract with Textract
alice-pdf input.pdf output/ --engine textract --aws-region eu-west-1

# Extract with pdfplumber (free and local, tolerant of irregular borders)
alice-pdf input.pdf output/ --engine pdfplumber

# Extract with pdfplumber with minimum table size constraints
alice-pdf input.pdf output/ --engine pdfplumber --pdfplumber-min-rows 2 --pdfplumber-min-cols 3

# Read the tables declared in a tagged PDF
alice-pdf input.pdf output/ --engine tagged

# Extract with Camelot (local, fast for native PDFs)
alice-pdf input.pdf output/ --engine camelot --camelot-flavor stream

# Camelot: fix for tables with merged cells
alice-pdf input.pdf output/ --engine camelot --camelot-split-text --merge

# Specific pages
alice-pdf input.pdf output/ --pages "1-3,5"

# Merge all tables into one CSV
alice-pdf input.pdf output/ --merge

# With table schema for better accuracy (Mistral vision only)
alice-pdf input.pdf output/ --engine mistral --schema table_schema.yaml

# Debug mode
alice-pdf input.pdf output/ --debug
```

### Options

**Common:**

- `--engine {mistral,mistral-ocr,textract,camelot,pdfplumber,tagged}`: Extraction engine (default: camelot)
- `--pages`: Pages to process (default: all). Examples: "1", "1-3", "1,3,5"
- `--dpi`: Image resolution, for the Mistral and Textract engines (default: 150)
- `-m, --merge`: Merge all tables into single CSV
- `--no-resume`: Delete the CSVs of a previous run on this PDF and reprocess all pages. Other files in the folder are kept (the tagged engine always reprocesses)
- `--json`: Print a JSON object with the files, their rows and columns, and the failed pages
- `-d, --debug`: Enable debug logging

Without `--engine` the engine is always Camelot. The paid engines run only when you ask for them, even if their API key is in the environment.

**Mistral OCR-specific:**

- `--table-format {html,markdown}`: Table format requested from the OCR endpoint (default: html)
- `--extract-header`: Include page headers in the output
- `--extract-footer`: Include page footers in the output
- `--api-key`: Mistral API key (alternative to env var)
- `--timeout-ms`: HTTP timeout in milliseconds (default: 60000)

**Mistral vision-specific:**

- `--model`: Mistral model (default: pixtral-12b-2409)
- `--schema`: Path to YAML/JSON schema file for custom prompt generation
- `--prompt`: Custom prompt (overrides --schema)
- `--api-key`: Mistral API key (alternative to env var)
- `--timeout-ms`: HTTP timeout in milliseconds (default: 60000)

**Textract-specific:**

- `--aws-region`: AWS region (or set AWS_DEFAULT_REGION)
- `--aws-access-key-id`: AWS access key (or set AWS_ACCESS_KEY_ID)
- `--aws-secret-access-key`: AWS secret key (or set AWS_SECRET_ACCESS_KEY)

**Camelot-specific:**

- `--camelot-flavor {lattice,stream}`: Extraction mode (default: lattice)
  - `lattice`: For tables with visible borders
  - `stream`: For tables without borders (whitespace-based)
- `--camelot-split-text`: Split text spanning multiple cells (useful for complex tables with merged cells)
- `--camelot-join-rows`: Join each row with only 1 or 2 filled cells to the next one, with a warning. Only for tables where long text breaks onto a row of its own: it also joins real rows

**pdfplumber-specific:**

- `--pdfplumber-min-rows`: Minimum number of rows for table detection (default: 1)
- `--pdfplumber-min-cols`: Minimum number of columns for table detection (default: 1)
- `--pdfplumber-strip-text` / `--no-pdfplumber-strip-text`: Enable/disable whitespace stripping in extracted text (default: strip)

### Scripts and AI agents

`alice-pdf --help` describes the whole behaviour, so that an AI agent can use the tool from there alone.

- stdout holds only the result: one file path per line, or a JSON object with `--json`. Progress, warnings and errors go to stderr
- Exit codes: `0` done, also with no tables; `1` runtime error or at least one failed page; `2` invalid usage, nothing written
- Pages that already have a CSV in the output folder are not extracted again, even if another engine wrote it. They are reported on stderr and have `"reused": true` in the JSON

```bash
alice-pdf input.pdf output/ --json | jq -r '.files[] | [.path, .rows] | @tsv'
```

## Table Schema

To improve extraction accuracy, create a YAML file describing the table structure:

```yaml
name: "housing_properties"
description: "Housing properties table"

columns:
  - name: "PROPERTY"
    description: "Property owner name"
    examples:
      - "ATER DI VENEZIA"
      - "COMUNE DI VENEZIA"

  - name: "UNIT"
    description: "Housing unit number"
    examples:
      - "2950010"
      - "170"

notes:
  - "Keep columns separate"
  - "Do NOT merge adjacent cells"
  - "All rows should have exactly N columns"
```

## How it works

### Mistral vision engine

1. Converts PDF pages to raster images (150 DPI default)
2. Sends images to Mistral API with structured prompt
3. Mistral API (Pixtral) analyzes image and extracts tables as JSON
4. Converts JSON to pandas DataFrame
5. Saves CSV per page + optional merge
6. Adds 'page' column for traceability

**Progressive Timeout Retry:**

When a page times out, the tool automatically retries with doubled timeouts:

- **Attempt 1**: 60 seconds (default timeout)
- **Attempt 2**: 120 seconds (2x timeout, if first attempt times out)
- **Attempt 3**: 240 seconds (4x timeout, if second attempt times out)

After 3 failed attempts, the page is skipped and processing continues with the next page. Non-timeout errors (authentication, rate limits, etc.) skip retry and move to the next page immediately.

### Mistral OCR engine

1. Converts PDF pages to raster images (150 DPI default)
2. Sends each image to the dedicated `/v1/ocr` endpoint
3. Receives tables as HTML (with real colspan/rowspan) or markdown
4. Parses them into a pandas DataFrame
5. Saves CSV per page + optional merge
6. Adds 'page' column for traceability

**Multi-level headers:** when columns are grouped under a spanning header, the levels are joined with ` - `, so a table grouping `KA 1` under `Higher Education` yields the column `Higher Education - KA 1`. The `html` format carries the real span markup, so prefer it when the header structure is complex.

**Note:** this engine does not accept `--schema` or `--prompt`. Use the Mistral vision engine when you need custom instructions.

### Textract engine

1. Converts PDF pages to raster images (150 DPI default)
2. Sends images to AWS Textract API
3. Textract analyzes document structure and extracts tables
4. Converts Textract response to pandas DataFrame
5. Saves CSV per page + optional merge
6. Adds 'page' column for traceability

**Note:** Textract does not support schema/prompt customization. Use Mistral if you need custom prompts.

### Camelot engine

1. Reads native PDF structure (no image conversion needed)
2. Detects tables using borders (`lattice`) or whitespace (`stream`)
3. Converts to pandas DataFrame
4. Saves CSV per page + optional merge
5. Adds 'page' column for traceability

**Best for:** Native PDFs (not scanned) with clear table structure. Fast and free (local processing).

If the selected pages carry no extractable text, the engine stops with a clear message instead of writing empty CSVs: that PDF is a scan, and needs `mistral-ocr` or `textract`. Pages beyond the last one are dropped from the selection with a warning.

## Output

Each extracted table is saved as:

- `{pdf_name}_page{N}_table{i}.csv`: CSV per table
- `{pdf_name}_merged.csv`: All tables merged (if --merge)

## Examples

### Example 1: Basic extraction (Camelot)

```bash
alice-pdf document.pdf output/
```

### Example 2: Mistral OCR extraction (for scanned PDFs)

```bash
alice-pdf document.pdf output/ \
  --engine mistral-ocr \
  --merge
```

### Example 3: pdfplumber extraction (tolerant of irregular borders)

```bash
alice-pdf document.pdf output/ \
  --engine pdfplumber \
  --pdfplumber-min-rows 2 \
  --pdfplumber-min-cols 3 \
  --merge
```

### Example 4: Textract extraction

```bash
alice-pdf document.pdf output/ \
  --engine textract \
  --aws-region eu-west-1 \
  --merge
```

### Example 5: Mistral vision with schema and merge

```bash
alice-pdf document.pdf output/ \
  --engine mistral \
  --schema table_schema.yaml \
  --pages "2-10" \
  --merge
```

### Example 6: High resolution and debug

```bash
alice-pdf document.pdf output/ \
  --engine mistral-ocr \
  --dpi 300 \
  --debug
```

### Example 7: tagged PDF, ready to try

A 15-page PDF exported from Excel, with one table across all pages:

```bash
curl -L -o rents.pdf https://raw.githubusercontent.com/aborruso/alice-pdf/main/sample/_05112025153637.pdf
alice-pdf rents.pdf output/ --engine tagged
```

You get a single file, `output/rents_table0.csv`, with 205 rows and the right column names. Two rows, on pages 11 and 12, have cells in the wrong column because the PDF tags them so: the command tells you which ones.

## Choosing an engine

**Use Mistral OCR (`mistral-ocr`) when:**

- The PDF is scanned, or the table has grouped/multi-level headers
- You want the lowest API cost
- No custom instructions are needed

**Use Mistral vision (`mistral`) when:**

- You need custom prompts or schema-driven extraction
- Tables have complex structure requiring specific instructions
- You want fine control over extraction behavior

**Use Textract when:**

- You need fast, reliable extraction on standard tables
- You prefer managed AWS infrastructure
- Schema customization is not required

**Use Camelot when:**

- PDF is native (not scanned)
- Tables have clear structure (borders or consistent spacing)
- You want local, free extraction (no API costs)
- Speed is critical for simple PDFs

**Use pdfplumber when:**

- PDF is native
- Tables have complex structures or inconsistent borders
- You want local extraction with no API costs
- Camelot fails to detect tables properly

**Use tagged when:**

- The PDF is tagged, for example exported from Word or LibreOffice with structure tags
- A table spans many pages: you get one CSV per table (`{name}_table{n}.csv`), not one per page
- Text overflows the cell borders and the other engines cut it

Rows and cells are read as they are tagged, so the result is as good as the tags. Where the table has vertical borders, alice-pdf compares the tags with the position of the text, and lists the cells that look out of place on stderr and in `misplaced_cells` with `--json`. It does not move them. A row split by a page change stays split in two rows. If the PDF has no tagged tables the command fails and suggests pdfplumber. The other engines tell you when a PDF has tagged tables.

**If the PDF has text, start from the free engines.** On four hard pages of a 98-page native PDF (109 rows, compared with its tags), the rows with the right values were 105 with pdfplumber, 105 with `mistral-ocr`, 104 with Textract and 93 with Camelot. The errors differ: the free engines cut or join cells, the OCR engines misread characters (`191` read as `19`) or silently correct typos of the original.

## Project Structure

```
alice-pdf/
├── alice_pdf/          # Main package source code
│   ├── cli.py          # CLI entry point, help text and argument parsing
│   ├── results.py      # Engine results and output files
│   ├── extractor.py    # Mistral vision engine implementation
│   ├── mistral_ocr_extractor.py # Mistral OCR engine
│   ├── textract_extractor.py  # AWS Textract engine
│   ├── camelot_extractor.py   # Camelot engine
│   ├── pdfplumber_extractor.py # pdfplumber engine
│   ├── tagged_extractor.py    # Tagged PDF engine
│   └── prompt_generator.py    # YAML schema to prompt converter
├── docs/               # Documentation
│   └── best-practices.md  # Comprehensive usage guide
├── sample/             # Example PDFs and schemas
│   ├── *.pdf           # Sample PDF files for testing
│   └── *.yaml          # Example table schemas
├── openspec/           # OpenSpec specifications
│   ├── AGENTS.md       # Agent instructions
│   └── specs/          # Change proposals and documentation
├── tests/              # Unit tests
└── tmp/                # Temporary test outputs (gitignored)
```

**Key directories:**

- `alice_pdf/`: Core library code
- `docs/`: User guides and best practices
- `sample/`: Example files and schemas for testing
- `openspec/`: Project specifications using OpenSpec format
- `tmp/`: Temporary directory for test outputs (not tracked in git)

## License

MIT License - Copyright (c) 2025 Andrea Borruso <aborruso@gmail.com>
