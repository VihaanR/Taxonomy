# IndoBio Taxonomy Engine

**eDNA metabarcoding for Indian rivers and coasts: from raw sequencer reads to species, legal protection status and biodiversity indices, in one upload.**

Smart India Hackathon, problem statement **SIH25042**: *Identifying Taxonomy and Assessing Biodiversity from eDNA Datasets* (Ministry of Earth Sciences / CMLRE, Software category).

**Live app:** https://indobio-taxonomy.vercel.app · **API docs (Swagger):** https://indobio-taxonomy.vercel.app/api/docs · **Demo video:** [`artifacts/launch_demo.mp4`](artifacts/launch_demo.mp4)

![IndoBio dashboard: MiFish demo run](docs/screenshot.png)

---

## Try it in 30 seconds

1. Open the live app.
2. Click **Run demo sample**.

The app loads a paired-end MiFish-U demo run (`sample_R1.fastq` + `sample_R2.fastq`) and analyses it end to end. You get 12 species, 3 of them WPA Schedule I (Ganges River Dolphin, Ganges Shark, Irrawaddy Dolphin), the diversity indices and an ecological report. No login, no API key.

## The problem

Global reference databases (GenBank, BOLD, SILVA) are skewed toward non-Indian taxa. Raw sequencer output needs clean-up before identification. A Latin name alone says nothing to an officer about the Wildlife (Protection) Act or IUCN status.

## What makes this different

1. **It never overclaims.**
   - **Rank-aware naming:** a species name, and with it the WPA/IUCN tags, needs ≥ 97% identity (adjustable). Weaker matches are named at genus, family or order, with no legal status. A near match to a protected species is listed as *possible, confirm* rather than raised as a false Schedule I alert.
   - **One assay, one marker:** a MiFish run is matched only against MiFish-region references. The app lists the species that assay *cannot* detect, so missing references are never read as "absent from the river".
2. **It handles real sequencer files.** Paired-end merging, IUPAC primer trimming with reverse-strand reorientation, and expected-error, length and `N` filtering run before clustering. On the demo, clean-up cuts 170 noisy OTUs (64 duplicate "fake species") down to the 12 true taxa.
3. **The reference is built from real sequences.**
   - 43 Indian taxa with NCBI GenBank sequences per marker.
   - For 25 vertebrates, the exact MiFish-U amplicon is cut from partial 12S records or complete mitogenomes by in-silico PCR.
   - Each taxon carries hand-checked WPA Schedule and IUCN status; uncertain values are left as `none`/`NE`, never guessed.
4. **It runs offline.** The pure-Python clusterer gives exactly the same result as plain edit-distance identity, using a k-mer prefilter and banded alignment (2,000 reads in under a second). VSEARCH is used when installed.

## How it works

```mermaid
flowchart LR
    A["FASTQ / FASTA<br/>(R1 + optional R2, .gz)"] --> B["Clean-up<br/>merge pairs · trim primers<br/>· quality filter"]
    B --> C["Dereplicate"]
    C --> D["OTU clustering 97%<br/>VSEARCH or exact Python"]
    D --> E["Match vs IndoTaxa-DB<br/>same marker only<br/>(semi-global, k-mer seeded)"]
    E --> F{"Identity"}
    F -->|"≥ 97%"| G["Species<br/>+ WPA / IUCN / endemic tags"]
    F -->|"85–97%"| H["Genus / family / order<br/>no legal tags,<br/>'possible protected' flag"]
    G & H --> I["Shannon · Simpson ·<br/>Chao1 · Pielou"]
    I --> J["Report: protected, threatened,<br/>water quality, alerts<br/>(template; optional Claude rewrite)"]
```

| Layer | Stack |
|---|---|
| Pipeline | Python 3.11, stdlib only (k-mer index, banded edit distance, in-silico PCR) |
| API | FastAPI, Pydantic v2 (`backend/app/schemas.py` is the contract) |
| UI | React 19, Vite, Tailwind CSS 4, d3-hierarchy; WCAG 2.1 AA (0 axe-core violations) |
| Report | Template-based. If `ANTHROPIC_API_KEY` is set, the summary is rewritten by Claude via the official `anthropic` SDK |
| Hosting | Vercel: static UI plus FastAPI as a Python function |

## Honest limits

- **Reptiles and MiFish:** the Gharial, both crocodiles and the Indian softshell turtle are **not detectable with MiFish**; its primers do not bind their 12S. They need a reptile-targeted assay. The app lists them under "cannot be detected".
- **Water-quality indicators** (diatoms, cyanobacteria) need their own rbcL / 16S assays; a MiFish sample cannot report them.
- **The demo data is synthetic:** it is generated from the real references with realistic sequencing errors and quality scores. It is not a field sample.
- **The reference is NCBI-only.** CMLRE, ZSI, BSI and NBFGR collections are the intended next sources; none are integrated yet.
- **Some legal statuses** in `data/taxa.csv` are marked uncertain and need expert review. For example, the Golden Mahseer is listed as `none` for WPA pending confirmation.
- **Not yet built:** beta diversity (multi-sample) and persistence (runs are kept in memory). The hosted API takes uploads up to 4.5 MB (Vercel limit); run it locally for larger files.

## Run locally

```bash
cd backend && uv sync && DEMO_MODE=offline uv run uvicorn app.main:app --port 8010   # API
cd frontend && npm install && npm run dev                                           # UI at http://localhost:5173
cd backend && uv run pytest                                                          # 59 tests
```

Reference data and demo: `python scripts/fetch_reference.py` (NCBI, idempotent) and `python scripts/make_demo_sample.py`.

## Problem statement context

| Field | Value |
|---|---|
| Problem statement ID | SIH25042 |
| Title | Identifying Taxonomy and Assessing Biodiversity from eDNA Datasets |
| Organisation | Ministry of Earth Sciences (MoES) / Centre for Marine Living Resources and Ecology (CMLRE) |
| Category | Software |

Intended users: MoES/CMLRE survey teams, state forest departments, the National Biodiversity Authority and state biodiversity boards, and environmental impact assessment auditors who need non-invasive, legally contextualised biodiversity baselines.

*Prototype for Smart India Hackathon. Not an official Government of India service.*
