# Sprint 1: IndoBio Taxonomy Engine (5-hour hackathon sprint)

Branch `sprint-1`. Phases follow the `phase-*` skills.

| Phase | Status | Evidence |
|---|---|---|
| 1. Discover | Done | API contract `backend/app/schemas.py`, `docs/api-contract.md`, mock run |
| 2. Backend | Done | Pipeline + FastAPI. Fixed: exact fast clustering (k-mer prefilter + banded edit distance), semi-global read-vs-reference annotation |
| 3. Frontend | Done | Vite + React 19 + Tailwind dashboard, browser e2e verified |
| 4. Polish | Done | See below |
| 5. Audit | Done | `docs/AUDIT_REPORT.md`: 59 tests, 0 axe violations, 0 console errors, 8 fixes incl. rank-aware species naming and single-marker (MiFish) matching |
| 6. Launch | Done | Live at https://indobio-taxonomy.vercel.app (Vercel, HTTP 200 < 1 s; real run verified in Chrome; 0 runtime errors). 60 s video `artifacts/launch_demo.mp4` (Hyperframes check passed, −14.8 LUFS). Pitch README. Tag `v1.0.0-hackathon`. Stripe skipped by decision (no billing in a free government biodiversity tool). Railway backend deferred to later, per the user. |

Note: phases 1–3 were run from the approved plan without loading the `phase-discover`, `phase-backend` and `phase-frontend` skills. Phases 4–6 use them (`phase-polish`, `phase-audit`, `phase-launch`).

## Phase 4 (Polish) scorecard

- **Style (user's choice): light, government-grade.** Noto Sans, DBIM body ink `#150202`, body line height ≥ 1.5, `lang="en-IN"`, skip link, `role=status`/`role=alert` messages, Lucide SVG icons instead of emoji, a footer with ownership and data sources (states that this is not an official GoI service; no State Emblem).
- **Motion (user's choice): full.**
  - Focal moment: the sunburst opens radially from the centre outward, kingdom to species.
  - 50 ms staggered entry, capped at 600 ms.
  - Spring settle on badges and alerts; 3D hover tilt on metric tiles; loading skeletons.
  - The `prefers-reduced-motion` setting keeps only the opacity fades.
- **State:** the app has a single view state (idle, running, error, done), so a failed upload no longer leaves the previous run's results on screen.
- **Read clean-up (added at the user's request):**
  - Paired-end merging, IUPAC primer trimming with reverse-strand reorientation, and expected-error, length and `N` filters.
  - New realistic demo files: `data/demo/sample.fastq` and `sample_R1.fastq`/`sample_R2.fastq`. Synthetic primers, Phred quality decay, failed reads, primer dimers, off-target reads.
  - Effect on the demo: 170 OTUs (64 duplicate "fake species") without clean-up, down to 12 OTUs that are exactly the 12 true taxa, at 100% identity.
- **Code-review fixes made here:**
  - gzip-bomb cap (500 MB) and UTF-8 BOM acceptance
  - reverse-strand reads (handled by primer orientation)
  - stale results after an error
  - fractional min-reads input
  - sunburst unknown-lineage and internal-node reads
- **Checks:**
  - 48 backend tests pass.
  - `npm run build` is clean.
  - Visual check at 1028 px and 390 px.
  - The impeccable detector flags 1 advisory: elastic easing, kept deliberately because `phase-polish` asks for it on badges and alerts.
- **Not done:** the `sidecar://science_biomolecular_structure_viewer_mcp` step (no such tool in this session; this app shows no protein structures).

## Open items after Sprint 1

0. Reptiles the README highlights (Gharial, crocodiles, Indian softshell turtle) are **not detectable with MiFish**. Detecting them needs a reptile-targeted assay (e.g. a vertebrate 16S/12S primer pair) and matching references. Say so to judges rather than implying MiFish covers them.

1. Uncertain legal statuses in `data/taxa.csv` need human checking. Most important: *Tor putitora* WPA (the README says Schedule I, but it is unverified and set to `none`). Also *Chitra indica* WPA, and the IUCN status of *Chelonia mydas*, *Nilssonia gangetica*, *Epinephelus lanceolatus* and *Bagarius yarrelli*.
2. agy (via agent-bridge) stalled with no output on 3 jobs; the router worktrees are still in `~/.agent-bridge/worktrees/`.
3. Hosted uploads are capped at 4.5 MB by Vercel; move the API to Railway (planned) for full-size runs.
4. Vercel is linked to github.com/VihaanR/Taxonomy: pushes now trigger deploys.
