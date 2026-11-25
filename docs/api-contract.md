# API contract

Source of truth: `backend/app/schemas.py`. Frontend mock: `frontend/src/mocks/sample-run.json`. All three change together.

Base path: `/api`. JSON responses. Runs are processed synchronously and kept in memory (no persistence this sprint).

| Method | Path | Request | Response |
|---|---|---|---|
| GET | `/api/health` | — | `Health` |
| POST | `/api/runs` | `multipart/form-data`: `file` (FASTA/FASTQ, optionally `.gz`, max 50 MB) + `RunRequest` fields (`identity`, `min_abundance`, `sample_name`) | `RunResult` (201) |
| GET | `/api/runs/{id}` | — | `RunResult`, 404 if unknown |
| GET | `/api/runs` | — | `list[RunResult]` without `otus` (summary list, newest first) |
| GET | `/api/reference/taxa` | — | `list[ReferenceTaxon]` |

## Errors

- `400` unreadable/empty file or wrong format → `{"detail": "<reason>"}`
- `413` file over 50 MB
- `422` invalid form fields (FastAPI default)
- A pipeline failure after parsing returns `RunResult` with `status: "failed"` and `error` set.

## Behaviour notes

- OTU ids are `OTU_1..N` ordered by descending abundance; ties broken by centroid sequence (deterministic).
- Clustering engine: VSEARCH if on `PATH` and `DEMO_MODE != offline`, else the Python fallback. Reported in `stats.engine`.
- Annotation pass 1: best global identity vs `data/indotaxa.fasta`; below 0.85 → unassigned (`taxon: null`). Pass 2: attach endemic region / WPA / IUCN / bioindicator from `data/taxa.csv`.
- `data/taxa.csv` columns: `scientific_name,common_name,group,lineage,marker,wpa_schedule,iucn,endemic_region,bioindicator`. `lineage` is pipe-separated (`Animalia|Chordata|...|Genus species`); enum columns use the exact enum values from `schemas.py`. `data/indotaxa.fasta` headers: `>{reference_id} {scientific_name}|{marker}`.
- Diversity is computed over OTU abundances (all OTUs, assigned or not).
- Report: template always; if `ANTHROPIC_API_KEY` is set, the summary is rewritten by an LLM and `generated_by` holds the model id. LLM failure falls back to the template silently.
