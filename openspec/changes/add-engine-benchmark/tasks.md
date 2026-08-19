# Tasks: Add Engine Benchmark Script

**Change ID**: add-engine-benchmark

## Implementation Tasks

### Phase 1: Core Script

- [ ] Create `scripts/benchmark_engines.sh` executable script
- [ ] Add PDF type detection function (check extractable text with PyMuPDF)
- [ ] Add timestamp generation for versioned output directories
- [ ] Implement engine execution loop (camelot, pdfplumber, mistral, mistral-ocr, textract)
- [ ] Add timing measurement for each engine run
- [ ] Implement graceful skip for missing API credentials (MISTRAL_API_KEY, AWS)

### Phase 2: Metadata & Output

- [ ] Create `benchmarks/YYYY-MM-DD/` directory structure
- [ ] Generate `metadata.json` with timing, costs, PDF characteristics
- [ ] Generate `README.md` with human-readable summary tables
- [ ] Add engine success/failure tracking
- [ ] Count output files per engine

### Phase 3: Documentation

- [ ] Update `docs/best-practices.md` with benchmark results section
- [ ] Add engine selection decision matrix based on PDF type
- [ ] Document benchmark script usage in README.md
- [ ] Add cost/quality trade-off analysis from benchmark data

### Phase 4: Validation

- [ ] Test script with both sample PDFs
- [ ] Verify graceful handling of missing API keys
- [ ] Verify output directory structure matches spec
- [ ] Verify metadata.json format
- [ ] Verify README.md generation

### Phase 5: Git Integration

- [ ] Add `.gitattributes` for better CSV diffs in benchmarks/
- [ ] Create initial benchmark run and commit to git
- [ ] Update `LOG.md` with benchmark feature

## Dependencies

- **Phase 2** depends on **Phase 1** (core script must exist)
- **Phase 3** depends on **Phase 2** (need benchmark data to document)
- **Phase 4** can run in parallel with **Phase 3**
- **Phase 5** depends on **Phase 4** (validate before committing)

## Validation Criteria

Each task is complete when:

1. **Script execution**: Runs without errors on both sample PDFs
2. **Output verification**: Directory structure matches spec
3. **Metadata validation**: JSON is valid and contains required fields
4. **Documentation**: README.md is generated and formatted correctly
5. **Error handling**: Script completes even with missing API credentials
6. **Performance**: Benchmark completes in <5 minutes per PDF

## Estimated Effort

- **Phase 1**: 2 hours (core logic, error handling)
- **Phase 2**: 1 hour (metadata generation, JSON formatting)
- **Phase 3**: 1 hour (documentation updates)
- **Phase 4**: 30 minutes (testing and validation)
- **Phase 5**: 30 minutes (git setup and initial run)

**Total**: ~5 hours
