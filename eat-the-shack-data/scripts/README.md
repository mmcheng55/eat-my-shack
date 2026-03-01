# Scripts Directory

Utility scripts for batch processing and analysis.

## Main Scripts

### batch_merge.py
Process all markdown files in the `sample/` directory and merge them into a unified knowledge graph.

**Usage:**
```bash
python scripts/batch_merge.py
```

**Features:**
- Processes all .md files in sample/ directory
- Uses LLM semantic matching to merge duplicates
- Calculates PageRank importance
- Generates comprehensive reports

### analyze_merging.py
Analyze the results of batch merging and generate detailed statistics.

**Usage:**
```bash
python scripts/analyze_merging.py
```

**Output:**
- Multi-document concept analysis
- Importance distribution
- Semantic variant detection
- Exports `concept_merging_analysis.json`

### view_reports.py
Display a summary of all generated reports and statistics.

**Usage:**
```bash
python scripts/view_reports.py
```

## Utility Scripts

### process_lecture.py
Process a single lecture file (legacy).

### merger_old.py
Old version of the merger module (kept for reference).

### read.py, join.py
Helper utilities for data processing.

## Generated Outputs

All scripts output their results to the `../outputs/` directory.
