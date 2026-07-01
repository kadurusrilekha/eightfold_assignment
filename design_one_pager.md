# Technical Design: Multi-Source Candidate Data Transformer

## Objective
The system ingests candidate information from multiple structured and unstructured sources and produces a single trustworthy canonical profile. The design prioritizes determinism, explainability, and graceful degradation when sources are missing or malformed.

## Pipeline
1. Intake and detection: identify available source types such as recruiter CSV, ATS JSON, GitHub API, LinkedIn profile, resume text, and recruiter notes.
2. Extraction: parse each source into candidate facts without inventing data.
3. Normalization: convert phones to E.164, dates to YYYY-MM, countries to ISO-like canonical values, and skills to canonical names.
4. Merge and confidence: merge values with source-priority rules, keep provenance for every accepted fact, and compute a confidence score from source trustworthiness.
5. Projection: project the canonical record to a requested output shape via runtime config, supporting field selection, renaming, normalization, missing-handling, and optional provenance/confidence.
6. Validation: verify that projected values conform to the requested types before returning them.

## Canonical schema
The core record contains a fixed set of fields: candidate_id, full_name, emails, phones, location, links, headline, years_experience, skills, experience, education, provenance, and overall_confidence.

## Merge policy
- Structured sources such as recruiter CSV and ATS JSON are treated as higher-confidence than text-derived sources.
- Name, title, and contact values are updated only when the incoming source is higher priority or the current value is empty.
- Lists such as emails, phones, and skills are deduplicated.
- Provenance records the field, source, and method used for each accepted value.

## Runtime config
The projection layer is separate from the canonical record. A runtime config can:
- select a subset of fields;
- rename or remap fields through the from key;
- apply field-level normalization such as E.164 or canonical skill names;
- toggle provenance and confidence;
- define behavior for missing values as null, omit, or error.

## Edge cases handled
- Missing or malformed sources are ignored without crashing the run.
- Conflicting values are resolved deterministically using source priority.
- Garbage text may extract partial contact details but never invent a full name.
- Invalid phone numbers are dropped rather than converted to guessed values.

## Intentional scope limits
- Advanced NLP-based resume parsing and full OCR are intentionally left out for this version.
- The system focuses on a reliable, explainable core rather than broad, brittle extraction heuristics.
