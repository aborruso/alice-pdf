# Proposal: Add Engine Benchmark Script

**Change ID**: `add-engine-benchmark`
**Status**: Draft
**Author**: Claude Code
**Created**: 2025-12-27

## Problem Statement

Users need objective data to choose the optimal extraction engine for their PDFs. Currently, there's no systematic way to compare engine performance across different PDF types (native text vs scanned images).

Recent testing revealed:

- **test.pdf** (native text PDF): Textract > Mistral OCR 3 > Camelot (errors on complex tables)
- **test_01.pdf** (scanned image PDF): Textract > Mistral OCR 3 @ 300 DPI > Mistral OCR 3 @ 150 DPI

Converting native PDFs to images for OCR engines introduces quality loss, yet Textract still outperforms native extraction (Camelot) on complex tables.

## Proposed Solution

Create a benchmark script (`scripts/benchmark_engines.sh`) that:

1. Runs all 5 engines on sample PDFs (test.pdf, test_01.pdf)
2. Stores outputs in versioned `benchmarks/` directory
3. Generates metadata (execution time, API costs, file sizes)
4. Documents PDF characteristics (text-based vs scanned)

This provides:

- **Evidence-based engine selection** guidelines
- **Regression detection** when engines change
- **Cost/quality trade-off** data for documentation

## Scope

### In Scope

- Bash script to automate extraction across all engines
- Versioned output directory (`benchmarks/YYYY-MM-DD/`)
- Metadata capture (timing, file sizes, PDF type)
- Documentation update with benchmark results
- Two reference PDFs with different characteristics

### Out of Scope

- Automated quality scoring (manual review required)
- Real-time cost calculation (static estimates only)
- CI/CD integration (future enhancement)
- Additional sample PDFs beyond test.pdf and test_01.pdf

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| API costs for running benchmark | Low ($0.10-0.50 per run) | Document expected costs, run manually |
| Large benchmark outputs in git | Medium | Use .gitattributes for CSV diff, limit to key samples |
| AWS credentials required | Low | Document prerequisites, gracefully skip if unavailable |
| Mistral API key required | Low | Document prerequisites, gracefully skip if unavailable |

## Success Criteria

- [ ] Script runs all 5 engines on both sample PDFs
- [ ] Outputs stored in `benchmarks/YYYY-MM-DD/` with clear naming
- [ ] Metadata JSON includes timing and PDF characteristics
- [ ] Documentation updated with engine selection guidance
- [ ] Script gracefully handles missing API keys

## Open Questions

1. Should benchmark outputs be committed to git or gitignored?
   - **Recommendation**: Commit to document evolution, use .gitattributes for better diffs
2. Should script run sequentially or in parallel?
   - **Recommendation**: Sequential for accurate timing measurement
3. What metadata format: JSON, YAML, or Markdown table?
   - **Recommendation**: JSON for machine-readability, Markdown summary for humans

## Related Changes

- None (standalone capability)

## Next Steps

1. Create spec for benchmark script capability
2. Draft tasks.md with implementation steps
3. Validate with `openspec validate add-engine-benchmark --strict`
