# Hyperframes Composition Brief: IndoBio Taxonomy Engine

## Objective
Create a 60-second launch video for IndoBio Taxonomy Engine (SIH25042) for MoES/CMLRE judges.

## Output
- Composition directory: `brag-output/composition/`
- Rendered video: `brag-output/brag.mp4`, copied to `artifacts/launch_demo.mp4`
- Format: landscape, 1920x1080
- Duration: 60 s (phase-launch requirement, approved by the user; overrides brag's 15–25 s)

## Source material
- Project root: `V:/Projects/Taxonomy`
- Primary files read: `README.md`, `frontend/src/App.tsx`, `frontend/src/components/*` (UploadForm, RunOverview, OtuTable, Badges, Sunburst, ReportPanel), `frontend/src/index.css`, the real demo run output
- Product name: IndoBio Taxonomy Engine
- Strongest claim: "12 species. 3 under Schedule I." from one demo run, plus "It never overclaims" (rank-aware naming, undetectable list)
- Key UI moments to recreate: the "Run a sample" panel with the **Run demo sample** button; the Pipeline card with the clean-up line; the OTU table with Sch. I and IUCN badges; the diversity cards; the sunburst (`assets/screenshot.png` as the reference)
- Copy that must appear verbatim (from the product):
  - "Run demo sample", "MiFish-U (12S, fish and other vertebrates)", "MiFish region (12S)"
  - "1,902 merged", "100 did not merge", "37 too short or ambiguous, discarded", "1,865 of 2,002 pairs passed (93%)"
  - Species rows: Labeo rohita (Rohu, LC); Tor putitora (Golden Mahseer, EN); Catla catla (Catla, LC); Platanista gangetica (Ganges River Dolphin, Sch. I, EN, Ganga–Brahmaputra basin); Tenualosa ilisha (Hilsa, LC); Wallago attu (Wallago Catfish, VU); Glyphis gangeticus (Ganges Shark, Sch. I, CR); Orcaella brevirostris (Irrawaddy Dolphin, Sch. I, EN). Identity 100.0% each.
  - "18 reference species cannot be detected with the MiFish region"
  - "genus-level match", "protected relative: confirm"
  - Shannon H′ 1.66 · Simpson 1−D 0.747 · Pielou J′ 0.668
  - "Prototype for Smart India Hackathon problem statement SIH25042 (MoES / CMLRE). Not an official Government of India service."

## Creative direction
- Tone preset: polished
- Creative direction: quiet, credible public-science film for government judges
- Interpretation: 8 scenes with long holds, soft crossfades and slides, lots of whitespace; numbers and restraint carry it
- Angle, hook, outro, scene list: see `brag-plan.md` (the creative contract)
- Avoid: generic SaaS language, abstract filler, a dark or neon redesign, any State Emblem or government branding, any claim that the demo is a real field sample

## Visual identity
- Background #f4f6f8; panels #ffffff, 12 px radius, 1px rgba(0,0,0,0.06) hairline, soft offset shadow
- Text #150202; secondary #4b4545; accent #1757ac / #0e3d7e
- Group colours: fish #257de0, mammal #f47230, reptile #00b894; mixed ranks #cbd5e1
- Badges: Sch. I violet #5b21b6 with white text; IUCN EN orange-700 #c2410c, CR red-700 #b91c1c, VU amber-300 with dark text, LC emerald-100 with dark text
- Font: Noto Sans (load locally from `frontend/node_modules/@fontsource-variable/noto-sans` or `@font-face` in the composition); tabular numerals; monospace only for DNA reads and IDs

## Scene summary (60.0 s)
1. Water to reads, 6.0 s: "A Ganga river sample." (caption "synthetic demo run") → "2,002 DNA reads. Who lives here?" over faint drifting ACGT lines
2. The gap, 6.5 s: "Global DNA databases are skewed toward non-Indian species." / "And a Latin name says nothing about the law." chips "WPA 1972/2022", "IUCN Red List"
3. Run a sample, 9.5 s: the panel; cursor clicks **Run demo sample**; file names appear
4. Clean-up, 8.0 s: counters, then "1,865 of 2,002 pairs passed (93%)"
5. Who lives here, 11.0 s: 8 OTU rows one by one, then "12 species. 3 under Schedule I."
6. It never overclaims, 10.0 s: *Platanista* sp. genus-level card (no Sch. I badge, "protected relative: confirm") + "18 reference species cannot be detected with the MiFish region" (Gharial, Mugger, Indian Softshell Turtle, diatoms…) "Listed, not hidden."
7. The picture, 4.5 s: three diversity cards + sunburst radial reveal
8. Outro, 4.5 s: "Every claim earned." → "IndoBio Taxonomy Engine" · "SIH25042 · MoES / CMLRE" + disclaimer + music credit

## Audio
- Role: warm, understated bed
- Music: `assets/music/happy-beats-business-moves-vol-10-by-ende-dot-app.mp3` (60.00 s, ~110 BPM). Low volume; 1.5 s fade-out at the end
- Cue guidance: preset `<brag-skill>/assets/music/cues/happy-beats-business-moves-vol-10-by-ende-dot-app.music-cues.json`. Lock: the clean total near 20.19 s and the "12 species" headline near 30.01 s. OTU rows every other beat (~1.09 s)
- Audio-reactive: none (restraint for this tone)
- SFX: sparse. A soft UI click on the button press, light ticks on row arrivals, one soft chime on the headline. Use `<brag-skill>/assets/sfx/sfx-analysis.md`; prefer low high-frequency-risk files; never louder than the bed
- Copy chosen SFX into `composition/assets/`

## Hyperframes instructions
Follow the current `hyperframes` contract (`references/format.md`, `motion.md`, `look.md`), `hyperframes-registry`, `media-use` and `hyperframes-cli`. Skip the storyline step, SPEC.md, usage/history/feedback and REVIEW.md. `npx hyperframes check` is the gate. Keep everything local. Every factual line must come from the list above or the plan.
