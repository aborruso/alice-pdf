# Spec: Benchmark Script

**Capability**: benchmark-script
**Change**: add-engine-benchmark
**Version**: 1.0.0

## Overview

Automated benchmark script that runs all alice-pdf extraction engines on reference PDFs to generate comparative performance data for documentation and engine selection guidance.

## ADDED Requirements

### Requirement: Execute All Engines on Reference PDFs

The benchmark script MUST run all 5 extraction engines (mistral, mistral-ocr, textract, camelot, pdfplumber) on both test.pdf and test_01.pdf sample PDFs.

#### Scenario: Run benchmark on native text PDF

**Given** sample/test.pdf exists (native text PDF)
**When** the benchmark script executes
**Then** it MUST run all 5 engines with these parameters:
- camelot: default flavor (lattice)
- pdfplumber: default settings
- mistral: default model, no schema
- mistral-ocr: 150 DPI, HTML format
- textract: 150 DPI, eu-west-1 region

**And** outputs MUST be saved to `benchmarks/YYYY-MM-DD/test/engine-name/`

#### Scenario: Run benchmark on scanned image PDF

**Given** sample/test_01.pdf exists (scanned image PDF, no extractable text)
**When** the benchmark script executes
**Then** it MUST run all 5 engines with same parameters as native PDF
**And** outputs MUST be saved to `benchmarks/YYYY-MM-DD/test_01/engine-name/`

#### Scenario: Handle missing API credentials

**Given** MISTRAL_API_KEY is not set
**When** the benchmark script attempts to run mistral or mistral-ocr engines
**Then** it MUST log "Skipping mistral: MISTRAL_API_KEY not set"
**And** continue with remaining engines

**Given** AWS credentials are not configured
**When** the benchmark script attempts to run textract engine
**Then** it MUST log "Skipping textract: AWS credentials not found"
**And** continue with remaining engines

### Requirement: Capture Execution Metadata

The benchmark script MUST capture timing, cost estimates, and PDF characteristics for each engine run.

#### Scenario: Record timing for each engine

**Given** an engine extraction starts
**When** the extraction completes
**Then** the script MUST record:
- start_time (ISO 8601 format)
- end_time (ISO 8601 format)
- duration_seconds (decimal)

**And** save to `benchmarks/YYYY-MM-DD/metadata.json`

#### Scenario: Estimate API costs

**Given** an API-based engine completes (mistral, mistral-ocr, textract)
**When** writing metadata
**Then** the script MUST include estimated cost per page:
- mistral: "$0.001/page (estimated)"
- mistral-ocr: "$0.002/page (estimated)"
- textract: "$0.015/page (estimated)"
- camelot: "$0/page"
- pdfplumber: "$0/page"

#### Scenario: Detect PDF type

**Given** a PDF file to benchmark
**When** the script analyzes the PDF
**Then** it MUST detect and record:
- has_extractable_text: boolean
- total_pages: integer
- file_size_bytes: integer

**And** classify as "native" if has_extractable_text is true, else "scanned"

### Requirement: Generate Versioned Output Structure

The benchmark MUST create date-stamped output directories to track performance evolution over time.

#### Scenario: Create benchmark output directory

**Given** today's date is 2025-12-27
**When** the benchmark script starts
**Then** it MUST create directory structure:

```
benchmarks/2025-12-27/
├── test/
│   ├── camelot/
│   ├── pdfplumber/
│   ├── mistral/
│   ├── mistral-ocr/
│   └── textract/
├── test_01/
│   ├── camelot/
│   ├── pdfplumber/
│   ├── mistral/
│   ├── mistral-ocr/
│   └── textract/
├── metadata.json
└── README.md
```

#### Scenario: Prevent overwriting existing benchmarks

**Given** `benchmarks/2025-12-27/` already exists
**When** the benchmark script starts
**Then** it MUST append timestamp: `benchmarks/2025-12-27_14-30-00/`
**And** preserve existing benchmark data

### Requirement: Document Benchmark Results

The benchmark MUST generate human-readable summary alongside machine-readable data.

#### Scenario: Generate README summary

**Given** all engines have completed
**When** the benchmark finishes
**Then** it MUST create `benchmarks/YYYY-MM-DD/README.md` containing:
- PDF characteristics table (name, type, pages, size)
- Engine execution summary (success/skipped/failed)
- Timing comparison table
- Cost estimate comparison
- Output file counts per engine

**Example**:

```markdown
# Benchmark Results: 2025-12-27

## PDFs Tested

| PDF | Type | Pages | Size | Extractable Text |
|-----|------|-------|------|------------------|
| test.pdf | Native | 1 | 194 KB | Yes |
| test_01.pdf | Scanned | 1 | 265 KB | No |

## Engine Performance

| Engine | test.pdf | test_01.pdf | Avg Time | Est. Cost/Page |
|--------|----------|-------------|----------|----------------|
| camelot | 3.2s | FAILED | 3.2s | $0 |
| pdfplumber | 2.1s | 2.3s | 2.2s | $0 |
| mistral | 8.5s | 9.1s | 8.8s | $0.001 |
| mistral-ocr | 13.2s | 14.8s | 14.0s | $0.002 |
| textract | 6.1s | 6.4s | 6.3s | $0.015 |
```

## Constraints

- Script MUST be executable without alice-pdf installed (uses `alice-pdf` from PATH)
- Benchmark outputs SHOULD be committed to git for historical tracking
- Total benchmark runtime SHOULD NOT exceed 5 minutes per PDF
- API-based engines MUST respect rate limits (sequential execution)

## Dependencies

- alice-pdf CLI installed and in PATH
- (Optional) MISTRAL_API_KEY environment variable
- (Optional) AWS credentials configured
- PyMuPDF (fitz) for PDF analysis
- jq for JSON manipulation (or Python json module)
