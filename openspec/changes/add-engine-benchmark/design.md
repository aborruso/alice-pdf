# Design: Engine Benchmark Script

**Change ID**: add-engine-benchmark

## Architecture Overview

The benchmark script is a standalone Bash script that orchestrates alice-pdf CLI executions across all engines, captures performance metrics, and generates versioned output for historical tracking.

## Design Decisions

### 1. Bash Script vs Python Module

**Decision**: Use Bash script (`scripts/benchmark_engines.sh`)

**Rationale**:
- Simple orchestration logic (loop engines, measure time, save outputs)
- Leverages existing alice-pdf CLI (no need to import internals)
- Easy to run manually or in CI/CD
- Lower maintenance overhead than Python test harness

**Trade-offs**:
- JSON generation more verbose in Bash (use Python one-liner if needed)
- Less type safety than Python
- **Accepted**: Simplicity outweighs Python benefits for this use case

### 2. Versioned Output Directory Structure

**Decision**: Date-stamped directories (`benchmarks/YYYY-MM-DD/`)

**Rationale**:
- Track performance evolution over time (API improvements, engine updates)
- Git history shows when results changed
- Easy to compare benchmarks: `diff benchmarks/2025-01-15/ benchmarks/2025-12-27/`

**Trade-offs**:
- Repository size grows with each benchmark run
- **Mitigation**: Use `.gitattributes` for better CSV diffs, limit to key samples

**Alternative considered**: Single `benchmarks/latest/` directory
- **Rejected**: Loses historical context, harder to detect regressions

### 3. Metadata Format: JSON + Markdown

**Decision**: Dual format - `metadata.json` (machine) + `README.md` (human)

**Rationale**:
- JSON for programmatic analysis (CI/CD, scripts)
- Markdown for quick human review on GitHub
- Both generated from same data

**Structure**:

```json
{
  "benchmark_date": "2025-12-27T17:45:00Z",
  "pdfs": [
    {
      "name": "test.pdf",
      "type": "native",
      "pages": 1,
      "size_bytes": 198310,
      "has_extractable_text": true
    }
  ],
  "engines": [
    {
      "name": "textract",
      "pdf": "test.pdf",
      "status": "success",
      "duration_seconds": 6.234,
      "output_files": 1,
      "estimated_cost_per_page": 0.015
    }
  ]
}
```

### 4. PDF Type Detection Strategy

**Decision**: Use PyMuPDF to extract text, classify as "native" if >100 chars

**Rationale**:
- PDFs may have minimal extractable text (metadata, headers)
- Threshold avoids false positives
- Matches alice-pdf's existing PyMuPDF dependency

**Implementation**:

```bash
python3 -c "
import fitz
doc = fitz.open('$PDF_PATH')
text = doc[0].get_text()
print('native' if len(text) > 100 else 'scanned')
"
```

### 5. Error Handling Strategy

**Decision**: Continue on error, log failure, complete benchmark

**Rationale**:
- Missing API keys are expected (not everyone has Mistral/AWS)
- Engine failures shouldn't block other engines
- Partial results still valuable

**Behavior**:
```bash
if ! check_mistral_api_key; then
    echo "Skipping mistral: MISTRAL_API_KEY not set" | tee -a benchmark.log
    # Mark as skipped in metadata
    continue
fi
```

### 6. Execution Order

**Decision**: Sequential execution, not parallel

**Rationale**:
- Accurate timing measurement (no resource contention)
- Respect API rate limits
- Simpler logic

**Trade-off**: Longer total runtime (~2-3 minutes per PDF)
- **Accepted**: Benchmark is manual operation, accuracy > speed

### 7. Git Integration

**Decision**: Commit benchmark outputs to git

**Rationale**:
- Historical tracking of engine performance
- Evidence for documentation claims
- Regression detection

**Mitigations**:
- `.gitattributes` for better diffs: `*.csv diff=csv`
- Limit to 2 sample PDFs (not entire sample/ directory)
- Compress old benchmarks if size becomes issue

## Component Diagram

```
┌─────────────────────────────────────┐
│  scripts/benchmark_engines.sh       │
│                                     │
│  1. Detect PDF type (PyMuPDF)      │
│  2. Create output dirs              │
│  3. Loop engines:                   │
│     - camelot                       │
│     - pdfplumber                    │
│     - mistral (if API key)          │
│     - mistral-ocr (if API key)      │
│     - textract (if AWS creds)       │
│  4. Measure timing                  │
│  5. Generate metadata.json          │
│  6. Generate README.md              │
└─────────────────────────────────────┘
           │
           ├──> alice-pdf CLI (5 engines)
           │
           ├──> benchmarks/YYYY-MM-DD/
           │    ├── test/
           │    │   ├── camelot/*.csv
           │    │   ├── textract/*.csv
           │    │   └── ...
           │    ├── test_01/
           │    │   └── ...
           │    ├── metadata.json
           │    └── README.md
           │
           └──> git commit (versioned history)
```

## Alternative Approaches Considered

### Python Test Harness

**Approach**: pytest-based benchmark suite

**Pros**:
- Better error handling, type safety
- Integration with existing test infrastructure
- JSON generation simpler

**Cons**:
- More complex setup
- Requires importing alice_pdf internals (breaks CLI abstraction)
- Overkill for simple orchestration

**Rejected**: Bash script sufficient for current needs

### Single "Latest" Benchmark

**Approach**: Overwrite `benchmarks/latest/` on each run

**Pros**:
- Smaller repository size
- Simpler directory structure

**Cons**:
- Loses historical data
- No regression detection
- Can't track API improvements over time

**Rejected**: Historical tracking is key value proposition

### Real-Time Cost Calculation

**Approach**: Query Mistral/AWS pricing APIs for exact costs

**Pros**:
- Accurate cost data
- Reflects pricing changes

**Cons**:
- Additional API dependencies
- Pricing may not be exposed via API
- Overkill for estimates

**Rejected**: Static estimates sufficient for guidance

## Open Issues

1. **CSV diff strategy**: Git diffs on CSVs are noisy. Use `.gitattributes`?
   - **Resolution**: Add `*.csv diff=csv` to `.gitattributes`

2. **Large file handling**: If benchmarks grow, consider git-lfs?
   - **Resolution**: Monitor size, revisit if >50MB

3. **CI/CD integration**: Should benchmark run on every PR?
   - **Resolution**: No (costs money), manual trigger only

## Success Metrics

- Script completes in <5 minutes for both PDFs
- Metadata JSON is valid and parseable
- README.md renders correctly on GitHub
- Historical benchmarks show performance trends
- Documentation accurately reflects benchmark findings
