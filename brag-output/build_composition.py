"""Generate the Hyperframes composition for the IndoBio launch video.

Writes brag-output/composition/index.html and compositions/*.html.
All numbers on screen come from the real MiFish demo run of the app.
"""

import random
from pathlib import Path

OUT = Path(__file__).resolve().parent / "composition"
(OUT / "compositions").mkdir(parents=True, exist_ok=True)

BASE_CSS = """
@font-face { font-family: "Noto Sans HF"; src: url("assets/fonts/NotoSans.woff2") format("woff2"); font-weight: 100 900; }
#root { position: absolute; inset: 0; background: #f4f6f8; color: #150202; font-family: "Noto Sans HF", sans-serif; overflow: hidden; }
.panel { background: #ffffff; border: 1px solid rgba(0,0,0,0.07); border-radius: 18px; box-shadow: 0 2px 4px rgba(16,24,40,0.05), 0 18px 40px -16px rgba(16,24,40,0.18); }
.muted { color: #4b4545; }
.accent { color: #1757ac; }
.mono { font-family: "Source Code Pro", monospace; }
.tnum { font-variant-numeric: tabular-nums; }
.badge { display: inline-flex; align-items: center; gap: 8px; border-radius: 10px; padding: 6px 14px; font-size: 28px; font-weight: 700; white-space: nowrap; }
.sch1 { background: #5b21b6; color: #fff; box-shadow: 0 0 0 4px #ddd6fe; }
.iucn-CR { background: #b91c1c; color: #fff; }
.iucn-EN { background: #c2410c; color: #fff; }
.iucn-VU { background: #fcd34d; color: #451a03; }
.iucn-LC { background: #d1fae5; color: #064e3b; }
.chip { display: inline-flex; border-radius: 999px; padding: 10px 24px; font-size: 30px; font-weight: 600; background: #ffffff; border: 2px solid #cbd5e1; }
"""


def scene(sid: str, css: str, body: str, js: str) -> str:
    return f"""<template>
  <style>{BASE_CSS}{css}</style>
  <div id="root" data-composition-id="{sid}" data-width="1920" data-height="1080">
{body}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{js}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""


def words(text: str, cls: str = "w") -> str:
    return " ".join(f'<span class="{cls}">{w}</span>' for w in text.split())


# ---------------- Scene 1: reads (6.0 s) ----------------
rng = random.Random(7)
lines = "\n".join(
    f'<div class="read-line">{"".join(rng.choice("ACGT") for _ in range(84))}</div>' for _ in range(24)
)
s1 = scene(
    "reads",
    """
#reads-bg { position: absolute; left: 120px; top: 60px; font-family: "Source Code Pro", monospace; font-size: 28px; line-height: 56px; letter-spacing: 6px; color: rgba(23,87,172,0.17); }
#reads-l1 { position: absolute; left: 0; right: 0; top: 400px; text-align: center; font-size: 92px; font-weight: 700; letter-spacing: -1px; }
#reads-cap { position: absolute; left: 0; right: 0; top: 530px; text-align: center; font-size: 32px; }
#reads-l2 { position: absolute; left: 0; right: 0; top: 440px; text-align: center; font-size: 92px; font-weight: 700; letter-spacing: -1px; }
#reads-l2 .w { display: inline-block; }
""",
    f"""    <div id="reads-bg" data-layout-ignore data-layout-allow-overflow>{lines}</div>
    <div id="reads-l1" data-layout-allow-overlap>A Ganga river sample.</div>
    <div id="reads-cap" class="muted">synthetic demo run</div>
    <div id="reads-l2" data-layout-allow-overlap>{words("2,002 DNA reads.")} <span class="w accent">Who</span> <span class="w accent">lives</span> <span class="w accent">here?</span></div>""",
    """    tl.fromTo("#reads-bg", { y: 0 }, { y: -170, duration: 6, ease: "none" }, 0);
    tl.fromTo("#reads-l1", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }, 0.35);
    tl.fromTo("#reads-cap", { opacity: 0 }, { opacity: 1, duration: 0.3, ease: "power2.out" }, 0.6);
    tl.to(["#reads-l1", "#reads-cap"], { opacity: 0, filter: "blur(8px)", duration: 0.18, ease: "power3.in" }, 2.75);
    tl.fromTo("#reads-l2 .w", { opacity: 0, filter: "blur(6px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.13, stagger: 0.09, ease: "power4.out" }, 3.0);
    tl.to("#reads-l2", { opacity: 0, filter: "blur(8px)", duration: 0.2, ease: "power3.in" }, 5.75);""",
)

# ---------------- Scene 2: gap (6.5 s) ----------------
s2 = scene(
    "gap",
    """
#gap-wrap { position: absolute; left: 240px; top: 300px; width: 1440px; }
#gap-a, #gap-b { font-size: 64px; font-weight: 650; line-height: 1.25; letter-spacing: -0.5px; }
#gap-b { margin-top: 48px; }
#gap-chips { margin-top: 56px; display: flex; gap: 20px; }
.gw { color: #b8bcc4; }
""",
    f"""    <div id="gap-wrap">
      <div id="gap-a">{words("Global DNA databases are skewed toward non-Indian species.", "gw ga")}</div>
      <div id="gap-b">{words("And a Latin name says nothing about", "gw gb")} <span class="gw gb accent-to">the</span> <span class="gw gb accent-to">law.</span></div>
      <div id="gap-chips"><span class="chip" id="gap-c1">WPA 1972 / 2022</span><span class="chip" id="gap-c2">IUCN Red List</span></div>
    </div>""",
    """    tl.fromTo("#gap-a .ga", { color: "#b8bcc4" }, { color: "#150202", duration: 0.12, stagger: 0.08, ease: "none" }, 0.3);
    tl.fromTo("#gap-b .gb", { color: "#b8bcc4" }, { color: "#150202", duration: 0.12, stagger: 0.08, ease: "none" }, 2.7);
    tl.to("#gap-b .accent-to", { color: "#1757ac", duration: 0.2, ease: "power2.out" }, 3.6);
    tl.fromTo("#gap-c1", { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.5, ease: "expo.out" }, 3.9);
    tl.fromTo("#gap-c2", { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.5, ease: "expo.out" }, 4.05);
    tl.to("#gap-wrap", { opacity: 0, x: -60, filter: "blur(6px)", duration: 0.3, ease: "power3.in" }, 6.15);""",
)

# ---------------- Scene 3: run (9.5 s) ----------------
s3 = scene(
    "run",
    """
#run-panel { position: absolute; left: 200px; top: 150px; width: 1520px; height: 760px; padding: 56px 64px; box-sizing: border-box; }
#run-title { font-size: 48px; font-weight: 700; }
#run-sub { font-size: 28px; margin-top: 8px; }
.run-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 36px 56px; margin-top: 44px; }
.run-label { font-size: 28px; font-weight: 600; margin-bottom: 12px; }
.run-file { display: flex; align-items: center; gap: 18px; font-size: 28px; }
.run-choose { background: #eef1f4; border-radius: 10px; padding: 12px 20px; font-weight: 600; }
.run-select { border: 2px solid #cbd5e1; border-radius: 12px; padding: 16px 22px; font-size: 28px; }
.run-fname { font-weight: 600; color: #1757ac; }
#run-actions { position: absolute; left: 64px; bottom: 84px; display: flex; gap: 22px; align-items: center; }
.run-btn { border-radius: 12px; padding: 18px 30px; font-size: 28px; font-weight: 700; }
#run-primary { background: #1757ac; color: #fff; }
#run-demo { border: 2px solid #cbd5e1; background: #fff; }
#run-progress { position: absolute; left: 64px; right: 64px; bottom: 40px; height: 10px; border-radius: 6px; background: #e3e8ee; overflow: hidden; }
#run-bar { width: 100%; height: 100%; background: #1757ac; transform-origin: left center; }
#run-cursor { position: absolute; left: 0; top: 0; width: 44px; height: 56px; }
""",
    """    <div id="run-panel" class="panel" data-hold>
      <div id="run-title">Run a sample</div>
      <div id="run-sub" class="muted">FASTA or FASTQ, optionally gzipped. Add the R2 file to merge paired-end reads.</div>
      <div class="run-grid">
        <div><div class="run-label">Reads (R1 or single-end)</div><div class="run-file"><span class="run-choose">Choose File</span><span class="run-fname" id="run-f1">sample_R1.fastq</span></div></div>
        <div><div class="run-label">Mate reads (R2)</div><div class="run-file"><span class="run-choose">Choose File</span><span class="run-fname" id="run-f2">sample_R2.fastq</span></div></div>
        <div><div class="run-label">Primer pair</div><div class="run-select">MiFish-U (12S, fish and other vertebrates)</div></div>
        <div><div class="run-label">Marker region</div><div class="run-select">MiFish region (12S)</div></div>
      </div>
      <div id="run-actions"><span class="run-btn" id="run-primary">Run pipeline</span><span class="run-btn" id="run-demo">Run demo sample</span></div>
      <div id="run-progress"><div id="run-bar"></div></div>
    </div>
    <svg id="run-cursor" viewBox="0 0 22 28" data-layout-ignore><path d="M1 1 L1 22 L7 17 L11 26 L15 24 L11 15 L19 15 Z" fill="#150202" stroke="#ffffff" stroke-width="1.6" stroke-linejoin="round"/></svg>""",
    """    tl.fromTo("#run-panel", { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }, 0.15);
    tl.fromTo(["#run-f1", "#run-f2"], { opacity: 0 }, { opacity: 0, duration: 0.01 }, 0);
    tl.fromTo("#run-bar", { scaleX: 0 }, { scaleX: 0, duration: 0.01 }, 0);
    tl.fromTo("#run-cursor", { x: 1560, y: 980, opacity: 0 }, { x: 1560, y: 980, opacity: 1, duration: 0.3, ease: "power2.out" }, 1.1);
    tl.to("#run-cursor", { x: 596, y: 776, duration: 2.9, ease: "power2.inOut" }, 1.45);
    tl.to("#run-demo", { scale: 0.96, duration: 0.08, ease: "power2.in" }, 4.45);
    tl.to("#run-demo", { scale: 1, background: "#eef4fc", duration: 0.22, ease: "power3.out" }, 4.53);
    tl.to("#run-cursor", { scale: 0.9, duration: 0.08, ease: "power2.in" }, 4.45);
    tl.to("#run-cursor", { scale: 1, duration: 0.2, ease: "power3.out" }, 4.53);
    tl.to("#run-f1", { opacity: 1, duration: 0.25, ease: "power2.out" }, 4.75);
    tl.to("#run-f2", { opacity: 1, duration: 0.25, ease: "power2.out" }, 4.9);
    tl.to("#run-bar", { scaleX: 1, duration: 3.6, ease: "none" }, 5.1);
    tl.to("#run-cursor", { opacity: 0, duration: 0.3, ease: "power2.in" }, 6.2);
    tl.to("#run-panel", { opacity: 0, y: -40, filter: "blur(6px)", duration: 0.3, ease: "power3.in" }, 9.15);""",
)

# ---------------- Scene 4: cleanup (8.0 s) ----------------
s4 = scene(
    "cleanup",
    """
#cu-panel { position: absolute; left: 200px; top: 170px; width: 1520px; height: 740px; padding: 60px 72px; box-sizing: border-box; }
#cu-title { font-size: 48px; font-weight: 700; }
#cu-sub { font-size: 28px; margin-top: 10px; }
#cu-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 40px; margin-top: 70px; }
.cu-num { font-size: 104px; font-weight: 700; letter-spacing: -2px; }
.cu-lab { font-size: 28px; margin-top: 4px; }
#cu-total { position: absolute; left: 72px; right: 72px; bottom: 70px; padding-top: 36px; border-top: 2px solid #e3e8ee; font-size: 52px; font-weight: 600; }
""",
    """    <div id="cu-panel" class="panel">
      <div id="cu-title">Clean-up</div>
      <div id="cu-sub" class="muted">Pairs merged · primers trimmed · quality-filtered</div>
      <div id="cu-stats">
        <div id="cu-s1"><div class="cu-num tnum" id="cu-n1">0</div><div class="cu-lab muted">merged</div></div>
        <div id="cu-s2"><div class="cu-num tnum" id="cu-n2">0</div><div class="cu-lab muted">did not merge</div></div>
        <div id="cu-s3"><div class="cu-num tnum" id="cu-n3">0</div><div class="cu-lab muted">too short or ambiguous, discarded</div></div>
      </div>
      <div id="cu-total"><span class="accent tnum">1,865</span> of 2,002 pairs passed <span class="muted">(93%)</span></div>
    </div>""",
    """    tl.fromTo("#cu-panel", { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }, 0.1);
    const fmt = (v) => Math.round(v).toLocaleString("en-IN");
    [["#cu-n1", 1902, 0.7, 1.4], ["#cu-n2", 100, 1.5, 0.9], ["#cu-n3", 37, 2.2, 0.8]].forEach(([sel, end, at, dur]) => {
      const box = { v: 0 };
      tl.fromTo(sel, { opacity: 0 }, { opacity: 1, duration: 0.25, ease: "power2.out" }, at);
      tl.fromTo(box, { v: 0 }, { v: end, duration: dur, ease: "power2.out", onUpdate: () => { document.querySelector(sel).textContent = fmt(box.v); } }, at);
    });
    // beat-locked: 26.74s (local 4.74)
    tl.fromTo("#cu-total", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }, 4.74);
    tl.to("#cu-panel", { opacity: 0, x: -80, filter: "blur(6px)", duration: 0.3, ease: "power3.in" }, 7.65);""",
)

# ---------------- Scene 5: species (11.0 s) ----------------
rows = [
    ("Labeo rohita", "Rohu", 693, "LC", False),
    ("Tor putitora", "Golden Mahseer", 412, "EN", False),
    ("Catla catla", "Catla", 250, "LC", False),
    ("Platanista gangetica", "Ganges River Dolphin", 153, "EN", True),
    ("Tenualosa ilisha", "Hilsa", 87, "LC", False),
    ("Wallago attu", "Wallago Catfish", 49, "VU", False),
    ("Glyphis gangeticus", "Ganges Shark", 4, "CR", True),
    ("Orcaella brevirostris", "Irrawaddy Dolphin", 3, "EN", True),
]
row_html = "\n".join(
    f"""        <div class="sp-row{' sp-prot' if prot else ''}" id="sp-r{i}">
          <div class="sp-name"><i>{sci}</i><span class="muted sp-common">{common}</span></div>
          <div class="tnum sp-reads">{reads}</div>
          <div class="tnum sp-id">100.0%</div>
          <div>{'<span class="badge sch1">Sch. I</span>' if prot else '<span class="muted">—</span>'}</div>
          <div><span class="badge iucn-{iucn}">{iucn}</span></div>
        </div>"""
    for i, (sci, common, reads, iucn, prot) in enumerate(rows, 1)
)
beat_rows = [round(30.5 + 0.95 * i, 2) for i in range(8)]  # natural timing: each row readable >= 1.4 s
row_js = "\n".join(
    f'    tl.fromTo("#sp-r{i}", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.45, ease: "expo.out" }}, {round(t - 30, 2)});'
    for i, t in enumerate(beat_rows, 1)
)
s5 = scene(
    "species",
    """
#sp-panel { position: absolute; left: 160px; top: 96px; width: 1600px; height: 888px; padding: 36px 56px; box-sizing: border-box; }
#sp-head, .sp-row { display: grid; grid-template-columns: 1fr 160px 180px 170px 120px; align-items: center; column-gap: 24px; }
#sp-head { font-size: 28px; font-weight: 700; color: #4b4545; padding-bottom: 16px; border-bottom: 2px solid #e3e8ee; }
.sp-row { height: 92px; border-bottom: 1px solid #eef1f4; font-size: 32px; }
.sp-prot { background: rgba(91,33,182,0.06); }
.sp-name i { font-weight: 600; }
.sp-common { font-size: 28px; margin-left: 18px; }
.sp-reads, .sp-id { text-align: right; }
#sp-headline { position: absolute; left: 0; right: 0; top: 400px; text-align: center; font-size: 108px; font-weight: 800; letter-spacing: -2px; }
#sp-headline .hl { color: #5b21b6; }
""",
    f"""    <div id="sp-panel" class="panel" data-layout-allow-overlap>
      <div id="sp-head"><div>Taxon (12 OTUs, 8 shown)</div><div style="text-align:right">Reads</div><div style="text-align:right">Identity</div><div>WPA</div><div>IUCN</div></div>
{row_html}
    </div>
    <div id="sp-headline" data-layout-allow-overlap>12 species. <span class="hl">3 under Schedule I.</span></div>""",
    f"""    tl.fromTo("#sp-panel", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "expo.out" }}, 0.05);
    // natural timing (readability over beat-grid): rows 0.95 s apart from 30.5s
{row_js}
    // beat-locked: 38.74s (local 8.74)
    tl.to("#sp-panel", {{ opacity: 0.12, filter: "blur(6px)", duration: 0.35, ease: "power2.inOut" }}, 8.55);
    tl.fromTo("#sp-headline", {{ opacity: 0, filter: "blur(10px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }}, 8.74);
    tl.to("#sp-headline", {{ opacity: 0, filter: "blur(8px)", duration: 0.2, ease: "power3.in" }}, 10.78);""",
)

# ---------------- Scene 6: honest (10.0 s) ----------------
undetect = [
    ("Gavialis gangeticus", "Gharial"),
    ("Crocodylus palustris", "Mugger"),
    ("Nilssonia gangetica", "Indian Softshell Turtle"),
    ("Cyclotella meneghiniana", "diatom"),
    ("Microcystis aeruginosa", "cyanobacteria"),
]
und_html = "\n".join(
    f'          <div class="ho-item" id="ho-u{i}"><i>{sci}</i> <span class="muted">· {common}</span></div>'
    for i, (sci, common) in enumerate(undetect, 1)
)
und_js = "\n".join(
    f'    tl.fromTo("#ho-u{i}", {{ opacity: 0, x: 16 }}, {{ opacity: 1, x: 0, duration: 0.4, ease: "expo.out" }}, {5.7 + 0.16 * (i - 1):.2f});'
    for i in range(1, len(undetect) + 1)
)
s6 = scene(
    "honest",
    """
#ho-title { position: absolute; left: 200px; top: 110px; font-size: 64px; font-weight: 750; letter-spacing: -1px; }
.ho-card { position: absolute; top: 250px; width: 730px; height: 680px; padding: 48px 52px; box-sizing: border-box; }
#ho-left { left: 200px; }
#ho-right { left: 990px; }
.ho-kicker { font-size: 28px; font-weight: 600; color: #4b4545; }
#ho-pct { font-size: 96px; font-weight: 750; margin-top: 10px; }
#ho-name { font-size: 60px; margin-top: 28px; }
#ho-rank { font-size: 30px; margin-top: 8px; }
#ho-flag { margin-top: 30px; display: inline-flex; border-radius: 10px; padding: 10px 18px; font-size: 28px; font-weight: 700; background: #fef3c7; color: #78350f; }
#ho-note { position: absolute; left: 52px; right: 52px; bottom: 48px; font-size: 32px; font-weight: 600; }
#ho-count { font-size: 44px; font-weight: 700; line-height: 1.2; }
#ho-list { margin-top: 26px; }
.ho-item { font-size: 30px; padding: 10px 0; border-bottom: 1px solid #eef1f4; }
#ho-tag { position: absolute; left: 52px; right: 52px; bottom: 48px; font-size: 32px; font-weight: 600; }
""",
    f"""    <div id="ho-title">It never overclaims.</div>
    <div id="ho-left" class="ho-card panel">
      <div class="ho-kicker">A near match to a protected species</div>
      <div id="ho-pct" class="tnum">96% match</div>
      <div id="ho-name"><i>Platanista</i> sp.</div>
      <div id="ho-rank" class="muted">genus-level match</div>
      <div id="ho-flag">protected relative: confirm</div>
      <div id="ho-note">Below 97%, no WPA or IUCN tag.</div>
    </div>
    <div id="ho-right" class="ho-card panel">
      <div id="ho-count">18 reference species cannot be detected with the MiFish region</div>
      <div id="ho-list">
{und_html}
      </div>
      <div id="ho-tag" class="accent">Listed, not hidden.</div>
    </div>""",
    f"""    tl.fromTo("#ho-title", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }}, 0.25);
    tl.fromTo("#ho-left", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }}, 0.8);
    tl.fromTo("#ho-pct", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, 1.3);
    tl.fromTo(["#ho-name", "#ho-rank"], {{ opacity: 0, filter: "blur(6px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out", stagger: 0.1 }}, 2.0);
    tl.fromTo("#ho-flag", {{ opacity: 0, scale: 0.9 }}, {{ opacity: 1, scale: 1, duration: 0.45, ease: "back.out(1.4)" }}, 2.8);
    tl.fromTo("#ho-note", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, 3.4);
    tl.fromTo("#ho-right", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }}, 4.9);
{und_js}
    tl.fromTo("#ho-tag", {{ opacity: 0, filter: "blur(6px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }}, 7.2);
    tl.to(["#ho-title", "#ho-left", "#ho-right"], {{ opacity: 0, filter: "blur(6px)", duration: 0.25, ease: "power3.in" }}, 9.7);""",
)

# ---------------- Scene 7: picture (4.5 s) ----------------
s7 = scene(
    "picture",
    """
#pi-cards { position: absolute; left: 140px; top: 200px; width: 460px; display: flex; flex-direction: column; gap: 28px; }
.pi-card { padding: 28px 34px; }
.pi-name { font-size: 28px; font-weight: 600; color: #4b4545; }
.pi-val { font-size: 76px; font-weight: 700; letter-spacing: -1px; }
#pi-shot-wrap { position: absolute; left: 660px; top: 120px; width: 1140px; height: 840px; overflow: hidden; }
#pi-shot { width: 1140px; height: 802px; object-fit: cover; object-position: top left; border-radius: 18px; }
""",
    """    <div id="pi-cards">
      <div class="panel pi-card" id="pi-c1"><div class="pi-name">Shannon H′</div><div class="pi-val tnum">1.66</div></div>
      <div class="panel pi-card" id="pi-c2"><div class="pi-name">Simpson 1−D</div><div class="pi-val tnum">0.747</div></div>
      <div class="panel pi-card" id="pi-c3"><div class="pi-name">Pielou J′</div><div class="pi-val tnum">0.668</div></div>
    </div>
    <div id="pi-shot-wrap" class="panel"><img id="pi-shot" src="assets/screenshot.png" alt="IndoBio dashboard showing the MiFish demo run"></div>""",
    """    ["#pi-c1", "#pi-c2", "#pi-c3"].forEach((s, i) => tl.fromTo(s, { opacity: 0, x: -30 }, { opacity: 1, x: 0, duration: 0.5, ease: "expo.out" }, 0.15 + i * 0.12));
    tl.fromTo("#pi-shot-wrap", { clipPath: "circle(0% at 30% 70%)" }, { clipPath: "circle(140% at 30% 70%)", duration: 0.9, ease: "power3.out" }, 0.5);
    tl.to(["#pi-cards", "#pi-shot-wrap"], { opacity: 0, filter: "blur(6px)", duration: 0.25, ease: "power3.in" }, 3.72);""",
)

# ---------------- Scene 8: outro (4.5 s) ----------------
s8 = scene(
    "outro",
    """
#ou-line { position: absolute; left: 0; right: 0; top: 460px; text-align: center; font-size: 84px; font-weight: 700; letter-spacing: -1px; }
#ou-name { position: absolute; left: 0; right: 0; top: 380px; text-align: center; font-size: 112px; font-weight: 800; letter-spacing: -2px; }
#ou-sub { position: absolute; left: 0; right: 0; top: 530px; text-align: center; font-size: 40px; font-weight: 600; }
#ou-foot { position: absolute; left: 200px; right: 200px; top: 850px; text-align: center; font-size: 28px; line-height: 1.5; }
""",
    """    <div id="ou-line" data-layout-allow-overlap>Every claim earned.</div>
    <div id="ou-name" data-layout-allow-overlap>IndoBio Taxonomy Engine</div>
    <div id="ou-sub" class="accent">SIH25042 · MoES / CMLRE</div>
    <div id="ou-foot" class="muted">Prototype, not an official Government of India service.<br>Music: Sascha Ende (CC BY 4.0)</div>""",
    """    tl.fromTo("#ou-line", { opacity: 0, filter: "blur(8px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }, 0.1);
    tl.to("#ou-line", { opacity: 0, filter: "blur(8px)", duration: 0.18, ease: "power3.in" }, 1.75);
    // beat-locked: 57.01s (local 2.01)
    tl.fromTo("#ou-name", { opacity: 0, filter: "blur(10px)" }, { opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }, 2.01);
    tl.fromTo("#ou-sub", { opacity: 0 }, { opacity: 1, duration: 0.3, ease: "power2.out" }, 2.25);
    tl.fromTo("#ou-foot", { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" }, 0.1);""",
)

SCENES = [("reads", 0, 6.0, s1), ("gap", 6.0, 6.5, s2), ("run", 12.5, 9.5, s3), ("cleanup", 22.0, 8.0, s4),
          ("species", 30.0, 11.0, s5), ("honest", 41.0, 10.0, s6), ("picture", 51.0, 4.0, s7), ("outro", 55.0, 5.0, s8)]
for sid, _, _, html in SCENES:
    (OUT / "compositions" / f"{sid}.html").write_text(html, encoding="utf-8")

hosts = "\n".join(
    f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{start}" '
    f'data-duration="{dur}" data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080"></div>'
    for sid, start, dur, _ in SCENES
)
ticks = "\n".join(
    f'      <audio id="sfx-tick{i}" class="clip" data-start="{t + 0.03:.2f}" data-duration="0.05" data-track-index="{4 + (i % 2)}" data-volume="0.45" src="assets/sfx/{"click_003" if i % 2 else "click_005"}.ogg"></audio>'
    for i, t in enumerate(beat_rows, 1)
)
index = f"""<!doctype html>
<html lang="en-IN">
  <head><meta charset="utf-8"><title>IndoBio Taxonomy Engine: launch</title><script src="assets/lib/gsap.min.js"></script></head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="60" data-width="1920" data-height="1080">
      <div id="ground" style="position:absolute;inset:0;background:#f4f6f8"></div>
{hosts}
      <audio id="music" class="clip" data-start="0" data-duration="60" data-track-index="2" data-volume="0.55" data-fade-out="1.5" src="assets/music/happy-beats-business-moves-vol-10-by-ende-dot-app.mp3"></audio>
      <audio id="sfx-click" class="clip" data-start="17.03" data-duration="0.06" data-track-index="3" data-volume="0.9" src="assets/sfx/click2.ogg"></audio>
{ticks}
      <audio id="sfx-payoff" class="clip" data-start="38.77" data-duration="0.19" data-track-index="6" data-volume="0.8" src="assets/sfx/impactSoft_medium_001.ogg"></audio>
    </div>
    <script>
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""
(OUT / "index.html").write_text(index, encoding="utf-8")
print("wrote", len(SCENES), "scenes + index.html")
