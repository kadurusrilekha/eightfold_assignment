# Eightfold Candidate Data Transformer

This project implements a deterministic candidate-profile transformer that ingests multiple source types, normalizes values, merges conflicting data, records provenance, and projects a schema-valid output using a runtime config.

## What it does
- Handles at least one structured source and one unstructured source.
- Normalizes phones to E.164, dates to YYYY-MM, and skill names to canonical values.
- Merges values across sources without inventing data.
- Produces default output and a custom projection from the same canonical record.
- Exposes a simple CLI.

## Supported sources
- Structured: recruiter CSV export and ATS JSON
- Unstructured: GitHub API, LinkedIn profile, resume text, recruiter notes

## Run
```bash
c:/Users/91628/OneDrive/Desktop/eightfold/.venv/Scripts/python.exe run_pipeline.py sample_inputs/candidate_inputs.json sample_inputs/default_config.json output/default_profile.json
c:/Users/91628/OneDrive/Desktop/eightfold/.venv/Scripts/python.exe run_pipeline.py sample_inputs/candidate_inputs.json sample_inputs/custom_config.json output/custom_profile.json
```
The first command writes the canonical default schema to output/default_profile.json; the second applies the custom projection config to output/custom_profile.json.

## Output files
- output/default_profile.json: canonical profile with provenance and confidence.
- output/custom_profile.json: projected view with renamed fields and normalized skills.

## Tests
```bash
c:/Users/91628/OneDrive/Desktop/eightfold/.venv/Scripts/python.exe -m pytest -q
```

## Notes
- The implementation handles one structured source (recruiter CSV) and multiple unstructured sources (GitHub API, resume text, LinkedIn profile) in the sample data.
- The default schema is the canonical record with provenance and confidence.
- The custom config can rename or remap fields, normalize values, toggle provenance/confidence, and handle missing values.
- The design document source is in design_one_pager.md; a PDF placeholder is included at design_one_pager.pdf for convenience.
