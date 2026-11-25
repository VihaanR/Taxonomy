# Audit report: Sprint 1, Phase 5 (2026-11-25)

Scope: `backend/app`, `backend/pipeline`, `frontend/src`, `scripts`, `data/`. Expected load: one person or a judge running local demo files, not many users at once.

## Fixes made in this phase

| # | Finding (source) | Fix | Proof |
|---|---|---|---|
| 1 | An 85% match named a species and attached its WPA/IUCN tags, so an unlisted relative could raise a false Schedule I alert (side-agent note) | Matches are named by rank: species ≥ `species_identity` (default 0.97, set per run), genus ≥ 0.95, family ≥ 0.90, order ≥ 0.85. Legal and ecological tags are attached at species rank only. A protected closest match below species rank goes to `report.possible_protected` for confirmation | `tests/test_annotation.py` (3 new); real-data check: a read 96% similar to the *Platanista gangetica* reference is now *Platanista* sp., with no WPA tag and flagged for confirmation |
| 2 | Chao1 was meaningless with min-reads ≥ 2 (code review) | `chao1 = null` ("not estimable: singletons filtered") when singletons are removed | `tests/test_runner.py::test_chao1_not_estimable_when_singletons_filtered` |
| 3 | The LLM rewrite used a retired model id and swallowed errors (code review) | Official `anthropic` SDK 2.14.0, `claude-opus-5-5` (override with `ANTHROPIC_MODEL`), server-side refusal fallback, `effort: low`, refusal and truncation checks, logged failures, 30 s timeout | `tests/test_report.py` (fake client; no network or billing) |
| 4 | The run store grew without limit, and the reference was re-parsed and re-indexed on every request (code review) | At most 50 stored runs, oldest evicted first; `cached_reference()` reloads only when `taxa.csv` or `indotaxa.fasta` change on disk | Full suite |
| 5 | WCAG 1.4.3 contrast: heatmap cells 4.25:1, IUCN EN badge 3.59:1 (axe-core) | Ink text on light ramp steps, white from step 4; EN badge orange-700 | axe re-run: 0 violations |
| 6 | `aria-label` on role-less `<span>` placeholders, 18 nodes (axe-core) | Replaced with `sr-only` text | axe re-run: rule clear |
| 8 | The library had a different marker per group (cytb/COI/16S/rbcL) and no MiFish-region references, so a real single-marker sample could match only some species, and MiFish matched none (side-agent note) | Vertebrates fetched for 12S + COI. The MiFish-U region is cut by in-silico PCR from partial 12S records or complete mitogenomes into `MiFish` records (25 taxa). Runs declare a `marker` (set by the primer preset) and match only that region; `undetectable_taxa` lists what the assay cannot see. The demo was rebuilt from the real MiFish-U primers and amplicons | `tests/test_annotation.py` (marker filter, coverage list); MiFish demo: 12/12 species-level, 18 undetectable listed (incl. Gharial and crocodiles, whose 12S MiFish primers do not bind); the same reads matched against COI assign 0 |
| 7 | Dead code (`/ponytail-review`) | Removed: `cluster(engine=)`, `ReferenceDB.ready`, the unused lineage index in `RANK_CUTOFFS`, `_template_summary(otus)`, the unneeded `IUCN_NAME` export | Tests and build still pass |

Fixed earlier, in Phase 4: gzip-bomb cap, UTF-8 BOM acceptance, reverse-strand reads, stale results after an error, fractional min-reads, sunburst lineage edge cases, missing read clean-up.

## Pass 1: mechanical checks

| Check | Result |
|---|---|
| `cd backend && uv run pytest -q` | **59 passed** (exit 0) |
| `cd frontend && npm run build` (includes `tsc -b`) | **pass** |
| Secret scan (tracked + untracked, excluding lockfiles and sequence data) | none; no `.env` files |
| Risky sinks: `innerHTML`, `dangerouslySetInnerHTML`, `eval`, `shell=True`, `os.system`, `pickle`, SQL | none (there is no database) |
| Null-dereference: non-null assertions in TypeScript | 1 found and removed |
| Concurrency | The run store is only touched on the event loop. The reference cache can at worst be loaded twice at the same moment; that is harmless |
| CORS | Allows only `http://localhost:5173` |
| Uploads | 50 MB per file (413); gzip output capped at 500 MB; content-based format detection; client file names never used as paths; demo endpoint serves a fixed allowlist (path traversal tested → 404) |
| Design detector (`impeccable detect`) | 1 advisory: elastic easing, kept on purpose because `phase-polish` asks for it on badges and alerts |
| axe-core 4.x in Chrome, WCAG 2.0/2.1 A + AA, on the real demo result | **0 violations**, 31 rules passed. 25 "needs review" items are SVG text in the sunburst centre, which axe cannot measure; the text is dark slate on white |
| Console in Chrome | 0 errors |

## Pass 2: readiness

| Check | Result |
|---|---|
| TODO / FIXME / stubs / `NotImplemented` | none |
| Python import cycles (import every backend module) | none |
| Dead code (`/ponytail-review`) | 5 items found and deleted (fix #7) |

## Not done or not available

- **Sentry:** not set up. The demo runs offline on a local machine and no DSN exists; adding telemetry would send data to an outside service. Backend failures are logged with Python `logging`.
- **AgentShield, egm-implementation-readiness, understand-anything, firestore-rules-author:** these tools are not in this session, and the project has no Firestore. The grep-based checks above stand in for the first three.
- **VSEARCH path:** not exercised, because the binary is not installed. The Python clusterer is the tested path.
- **LLM rewrite against the live API:** tested only with a fake client; no API key is set.

## Accepted risks (local demo)

- No authentication and no rate limiting on `/api/runs`. Acceptable for a local, single-user demo; must be added before any shared deployment.
- Runs are stored in memory only and are lost on restart (by design for this sprint).
- Some WPA/IUCN statuses in `data/taxa.csv` still need human checking (see `SPRINT.md`).
