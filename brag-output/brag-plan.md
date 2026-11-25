# Brag Plan: IndoBio Taxonomy Engine

## What is this app?
It turns raw river-water DNA reads into named Indian species, their Wildlife (Protection) Act and IUCN status, and biodiversity indices, from one upload. It is honest about what it cannot see.

## The angle
"A river sample, read like a census." The impressive part is the jump from 2,002 anonymous DNA reads to "Ganges River Dolphin, Schedule I". The credible part is that it refuses to overclaim: weak matches get no legal tag, and species the assay cannot detect are listed, not hidden. Judges from MoES/CMLRE care about both.

## Hook (0–5.5 s)
A white screen fills with scrolling A/C/G/T read lines (real-looking FASTQ). One line: **"A Ganga river sample."** (small caption: "synthetic demo run") Then: **"2,002 DNA reads. Who lives here?"**

## Key moments
- Clean-up: the run card counts up "1,902 pairs merged · 100 failed · 37 primer dimers removed → 1,865 clean reads".
- Identification: OTU rows arrive one by one with species names; three get the violet **Sch. I** badge (Ganges River Dolphin, Ganges Shark, Irrawaddy Dolphin). Headline: "12 species. 3 under Schedule I."
- Honesty: a 96% match becomes "*Platanista* sp. (genus level): no legal tag, confirm". "18 species this assay can't see: listed, not hidden (incl. Gharial)."

## Outro / punchline
"Every claim earned." IndoBio Taxonomy Engine · SIH25042 · MoES / CMLRE · footer "Prototype. Not an official Government of India service."

## User flow worth showing
Entry: the "Run a sample" form with the MiFish-U preset → key action: cursor clicks **Run demo sample**, file names appear → result: pipeline card with clean-up stats, OTU table with badges, diversity cards and sunburst.

## Tone
- Preset: polished
- Creative direction: quiet, credible public-science film for government judges
- Interpretation: fewer, longer-held scenes, soft crossfades and slides, generous whitespace, no jokes. Confidence comes from the numbers and the restraint.

## Format: landscape, 1920x1080
## Duration: 60 s (phase-launch requires a 60-second launch video; the user approved 60 s, overriding brag's 15–25 s default)

## Visual identity (from the project)
- Background: canvas #f4f6f8, panels #ffffff with 1px rgba(0,0,0,0.06) hairline and a soft shadow
- Accent: #1757ac (hover/strong #0e3d7e); categorical: fish #257de0, mammal #f47230, reptile #00b894
- Text: #150202 (DBIM deep earthy brown), secondary #4b4545
- Badges: WPA Sch. I violet-800 #5b21b6 with white text; IUCN EN orange-700, CR red-700; eutrophic yellow
- Display + body font: Noto Sans (variable), tabular numerals for data; monospace only for DNA reads and IDs
- Strongest visual element: the OTU table with Sch. I badges, and the kingdom → species sunburst (`docs/screenshot.png` as a reference)

## Share copy (draft)
2,002 DNA reads from a (synthetic) Ganga sample → 12 species, 3 Schedule I, and an honest list of what the assay can't see. IndoBio Taxonomy Engine for #SIH2025 (SIH25042).

## Audio direction
- Role: warm, understated bed under a public-science film
- Music: `happy-beats-business-moves-vol-10-by-ende-dot-app.mp3` (exactly 60.00 s, ~110 BPM); credit "Music: Sascha Ende, ende.app (CC BY 4.0)"
- Music treatment: start at 0 s, low volume (bed, not lead), 1.5 s fade-out at the end
- Music cue guidance: preset read. Beats every ~0.546 s. Strong cues to target: 6.01 (problem lands), 12.56 (run starts), 20.19 (clean count lands), 30.01 (the "12 species · 3 Schedule I" headline), later outro cues detected at composition. Sequential OTU rows: one row every other beat (~1.09 s) so each name is readable.
- Audio-reactive treatment: none (restraint)
- SFX posture: sparse, motion-matched: a soft click on the button press, light UI ticks on row arrivals, one soft chime on the Schedule I headline
- Audio-coupled moments: cursor click; clean-up count-up; row-by-row arrivals
- Restraint rule: no whooshes, no impacts, no casino or keyboard spam; nothing louder than the bed

## Storyboard

### Scene 1 — Water to reads — 6.0 s
White canvas. Monospace A/C/G/T read lines drift up softly (decorative, low contrast). Center text: "A Ganga river sample." with small caption "synthetic demo run" (hold ≥ 1.8 s), then "2,002 DNA reads. Who lives here?" (hold ≥ 2 s).
Sequential/interaction: two lines in sequence
Audio intent: calm curiosity
Audio-coupled idea: none
Music: bed starts
Transition mood: soft → Scene 2

### Scene 2 — The gap — 6.5 s
Two short statements stacked: "Global DNA databases are skewed toward non-Indian species." / "And a Latin name says nothing about the law." Small chips under them: "WPA 1972/2022" · "IUCN Red List".
Sequential/interaction: line by line, each held ≥ 2.2 s
Audio intent: grounding
Audio-coupled idea: none
Transition mood: slide → Scene 3

### Scene 3 — Run a sample — 9.5 s
Recreate the "Run a sample" panel: file inputs, Primer pair "MiFish-U (12S, fish and other vertebrates)", Marker region "MiFish region (12S)". A cursor moves to **Run demo sample** and clicks; file names "sample_R1.fastq / sample_R2.fastq" appear; a slim progress shimmer runs.
Sequential/interaction: yes, simulated cursor click and file names appearing
Audio intent: tactile
Audio-coupled idea: soft click on press
Transition mood: clean → Scene 4

### Scene 4 — Clean-up — 8.0 s
Pipeline card: count-ups "1,902 pairs merged", "100 did not merge", "37 primer dimers removed", then the result "1,865 clean reads (93%)" lands on a strong cue (~20.2 s). Subline: "Merged · primers trimmed · quality-filtered".
Sequential/interaction: yes, three counters then the total
Audio intent: precise, satisfying
Audio-coupled idea: light ticks on counters
Transition mood: slide → Scene 5

### Scene 5 — Who lives here — 11.0 s
OTU table recreated: rows arrive one by one (every ~1.09 s): Labeo rohita · Rohu; Tor putitora · Golden Mahseer (EN); Catla catla; **Platanista gangetica · Ganges River Dolphin (Sch. I, EN)**; Tenualosa ilisha · Hilsa; … **Glyphis gangeticus · Ganges Shark (Sch. I, CR)**; **Orcaella brevirostris · Irrawaddy Dolphin (Sch. I, EN)**. Identity column "100.0%". Headline lands at ~30 s: "12 species. 3 under Schedule I."
Sequential/interaction: yes, row by row (show 8 rows; the rest summarised by the headline)
Audio intent: discovery
Audio-coupled idea: ticks on rows, soft chime on the headline
Transition mood: crossfade → Scene 6

### Scene 6 — It never overclaims — 10.0 s
Left card: "96% match" → "*Platanista* sp. · genus-level match · protected relative: confirm" (amber chip, no Sch. I badge). Caption: "Below 97%, no legal tag."
Right card: "18 species this assay can't see" with a few names (Gharial, Mugger, Indian Softshell Turtle, diatoms…) and "Listed, not hidden."
Sequential/interaction: left then right, each held ≥ 3.5 s
Audio intent: trust
Audio-coupled idea: none
Transition mood: soft → Scene 7

### Scene 7 — The picture — 4.5 s
Diversity cards (Shannon H′ 1.66, Simpson 1−D 0.747, Pielou J′ 0.668) and the sunburst resolving from the centre outward.
Sequential/interaction: cards in sequence, then sunburst
Audio intent: lift
Audio-coupled idea: none
Transition mood: crossfade → Scene 8

### Scene 8 — Outro — 4.5 s
"Every claim earned." (hold ≥ 1.5 s) → "IndoBio Taxonomy Engine" with "SIH25042 · MoES / CMLRE". Footer line: "Prototype. Not an official Government of India service. Music: Sascha Ende, ende.app (CC BY 4.0)".
Sequential/interaction: none
Audio intent: resolve
Music: fade out over the last 1.5 s

Total: 6.0 + 6.5 + 9.5 + 8.0 + 11.0 + 10.0 + 4.5 + 4.5 = **60.0 s**

**Music mood for this video:** warm, understated, optimistic
**Audio summary:** a low warm bed from start to fade, with only a click, row ticks and one chime marking the product's real actions.
