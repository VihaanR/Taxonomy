# API contract

Source of truth: `backend/app/schemas.py`. Frontend mock: `frontend/src/mocks/sample-run.json`. All three change together.

Base path: `/api`. JSON responses. Runs are processed synchronously and kept in memory (no persistence this sprint).

| Method | Path | Request | Response |
|---|---|---|---|
| GET | `/api/health` | — | `Health` |
| POST | `/api/runs` | `multipart/form-data`: `file` (FASTA/FASTQ, optionally `.gz`, max 50 MB), optional `file_r2` (paired-end mate) + `RunRequest` fields (`marker`, `identity`, `species_identity`, `min_abundance`, `sample_name`, `max_ee`, `min_length`, `forward_primer`, `reverse_primer`, `require_primers`) | `RunResult` (201) |
| GET | `/api/runs/{id}` | — | `RunResult`, 404 if unknown |
| GET | `/api/runs` | — | `list[RunResult]` without `otus` (summary list, newest first) |
| GET | `/api/reference/taxa` | — | `list[ReferenceTaxon]` |

## Errors

- `400` unreadable/empty file, wrong format, R1/R2 count mismatch, gzip output over 500 MB, or no reads left after clean-up → `{"detail": "<reason>"}`
- `413` file over 50 MB
- `422` invalid form fields (FastAPI default)
- A pipeline failure after parsing returns `RunResult` with `status: "failed"` and `error` set.

## Behaviour notes

- OTU ids are `OTU_1..N` ordered by descending abundance; ties broken by centroid sequence (deterministic).
- Read clean-up runs before dereplication (`backend/pipeline/preprocess.py`): merge R1 + reverse-complemented R2 by overlap (when `file_r2` is sent) → find the forward primer (IUPAC, ~10% mismatches) on either strand, re-orient reverse-strand reads, trim both primer sites → drop reads with expected errors > `max_ee` (FASTQ only), shorter than `min_length`, or containing `N`. Counts are returned in `stats.preprocessing`; `stats.total_reads` is the upload count before clean-up. No surviving reads → `400`.
- `marker` (`MiFish`, `12S`, `COI`, `16S`, `rbcL`, `cytb`, or omitted = all): only `data/indotaxa.fasta` records with that marker are used for matching. `stats.marker` echoes it and `stats.undetectable_taxa` lists taxa in `taxa.csv` with no reference for it (absent by construction, not by biology).
- Clustering engine: VSEARCH if on `PATH` and `DEMO_MODE != offline`, else the Python fallback. Reported in `stats.engine`.
- Annotation pass 1: best semi-global identity of the OTU centroid vs any stretch of a `data/indotaxa.fasta` record. Pass 2 names the match **by rank**: ≥ `species_identity` (form field, 0.95–1.0; default per marker: MiFish 0.985, 12S 0.98, rbcL 0.98, COI/16S/cytb 0.97) and a lead of at least 0.5 points over the best other species → species, with endemic region / WPA / IUCN / bioindicator from `data/taxa.csv`; ≥ 0.95 → genus (`taxon: "Platanista"`); ≥ 0.90 → family; ≥ 0.85 → order; below → unassigned. Legal and ecological tags are attached **only** at species rank. `closest_species` / `closest_protected` are always set; below species rank a protected closest match is listed in `report.possible_protected` for confirmation instead of raising an alert.
- `diversity.chao1` is `null` when `min_abundance > 1` (singletons removed, so Chao1 is not estimable).
- `data/taxa.csv` columns: `scientific_name,common_name,group,lineage,markers,wpa_schedule,iucn,endemic_region,bioindicator,status_verified`. `status_verified` (`yes`/`no`) = `no` marks WPA/IUCN values not yet expert-verified; it surfaces as `TaxonHit.status_verified` (default `true`) and the UI shows "unverified". `lineage` is pipe-separated (`Animalia|Chordata|...|Genus species`); enum columns use the exact enum values from `schemas.py`. `data/indotaxa.fasta` headers: `>{reference_id} {scientific_name}|{marker}`.
- Diversity is computed over OTU abundances (all OTUs, assigned or not).
- Report: template always; if `ANTHROPIC_API_KEY` is set, the summary is rewritten by Claude via the `anthropic` SDK (default `claude-opus-5-5`, override with `ANTHROPIC_MODEL`; server-side refusal fallback enabled) and `generated_by` holds the model id. Any failure is logged and the template is kept.
