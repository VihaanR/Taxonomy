# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project status

Pre-implementation. The repo currently contains only `README.md` (project spec). No source, build config, or tests exist yet — add the real build/lint/test commands here once the backend and frontend are scaffolded.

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
