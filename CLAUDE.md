# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project status

Sprint 1 (5-hour hackathon sprint, branch `sprint-1`). Backend pipeline + FastAPI in `backend/`; frontend in `frontend/`.
Reference data: `data/taxa.csv` (43 curated taxa with a `markers` list; WPA/IUCN values are hand-checked, uncertain ones set to `none`/`NE`) and `data/indotaxa.fasta` (NCBI sequences per taxon and marker, plus `MiFish` records cut by in-silico PCR; regenerate with `python scripts/fetch_reference.py`). Demo input: `data/demo/sample*.fastq`, a synthetic MiFish-U run (deterministic, `python scripts/make_demo_sample.py`).

## Non-obvious design points

- Annotation is read-vs-reference **semi-global** identity (`backend/pipeline/align.py`): amplicon reads are fragments of longer reference records, so whole-sequence global identity would leave everything unassigned.
- The Python clusterer is exact (same result as plain Levenshtein identity) but uses a k-mer prefilter + banded early-exit edit distance; keep both when touching `cluster.py`, or the 2,000-read demo goes from seconds to ~30 minutes.
- Read clean-up (`backend/pipeline/preprocess.py`) runs before dereplication: pair merge → primer trim (reorients reverse-strand reads) → expected-error/length/N filter.
- One assay reads one marker region. A run's `marker` (set by the primer preset: MiFish-U → `MiFish`, mlCOIintF/jgHCO2198 → `COI`) restricts matching to references for that region, and `stats.undetectable_taxa` lists curated taxa with no reference for it. Never match reads against all markers for real data. The `MiFish` marker holds exactly the MiFish-U insert, cut from partial 12S records or mitogenomes; generic partial 12S records usually do not span it.
- Species naming is rank-aware (`annotate_centroid` in `backend/pipeline/reference.py`): WPA/IUCN/endemic tags are attached **only** at species rank (≥ `species_identity`, default 0.97). Below that a match is named at genus/family/order and a protected closest match goes to `report.possible_protected`. Never attach legal status below species rank: it produces false Schedule I alerts.
- `backend/app/schemas.py` is the API contract; `docs/api-contract.md` and `frontend/src/mocks/sample-run.json` must change with it.

## Commands

All backend commands run from `backend/`.

```bash
uv sync                                              # install deps into backend/.venv
uv run uvicorn app.main:app --reload --port 8010     # start API at http://localhost:8010 (8000 is often reserved on Windows)
uv run pytest tests/test_diversity.py -q             # run one test file
```

Useful extras:

```bash
uv run pytest                                        # full suite
DEMO_MODE=offline uv run uvicorn app.main:app        # force the pure-Python clusterer
INDOBIO_DATA_DIR=/path/to/data uv run uvicorn app.main:app   # override reference data
```

Frontend (from `frontend/`, Vite proxies `/api` to `http://127.0.0.1:8010`; override with `API_PROXY_TARGET`):

```bash
npm install
npm run dev                        # http://localhost:5173
npm run build                      # tsc -b + vite build (the type-check gate)
VITE_USE_MOCK=true npm run dev     # UI only, renders src/mocks/sample-run.json
```

Reference data (from repo root, stdlib only):

```bash
python scripts/fetch_reference.py      # NCBI E-utilities, BOLD fallback; idempotent, appends missing taxa
python scripts/make_demo_sample.py     # regenerates data/demo/sample.fastq (fixed seed)
```

## What this is

**IndoBio Taxonomy Engine** — Smart India Hackathon entry for problem statement **SIH25042** (MoES / CMLRE): identify taxonomy and assess biodiversity from eDNA metabarcoding datasets, tuned for Indian endemic species.

## Planned architecture (from README)

Pipeline, in order:

1. **Input**: raw eDNA FASTQ/FASTA.
2. **Dereplication**: VSEARCH `--derep_fulllength`, preserving abundance weights.
3. **OTU clustering**: VSEARCH `--cluster_fast` at 97% identity.
   - Must have a **pure-Python deterministic streaming clusterer fallback** used when the VSEARCH binary is absent, and selected by `DEMO_MODE=offline`. The demo has to run fully offline with no external binaries.
4. **IndoTaxa-DB annotation (dual-pass)**: global alignment, then cross-reference against Indian endemic type-localities (Western Ghats, Ganga, Sundarbans, Arabian Sea, Bay of Bengal). Reference data unifies CMLRE, ZSI, BSI, NBFGR records.
5. **Conservation tagging**: WPA 1972/2022 Schedules I–IV and IUCN Red List categories (CR/EN/VU/NT/LC); bioindicator flags (clean-water diatoms vs. eutrophic cyanobacteria).
6. **Diversity analytics**: Shannon-Wiener H′, Simpson 1−D, Chao1 (S_obs + F1²/2F2), Pielou J′ = H′/ln S.
7. **AI ecological synthesis**: statutory compliance summary, water-quality highlights, habitat degradation alerts.

## Planned stack

- **Backend**: FastAPI on Python 3.11, Pydantic V2, SQLite/DuckDB, pytest.
- **Frontend**: React 19, Vite, Tailwind CSS; sunburst taxonomy chart and OTU abundance heatmap.
- **Bioinformatics**: VSEARCH binary + Python fallback (above).
