import { useRef, useState, type FormEvent } from "react";
import { Download, FileUp, FlaskConical, Play } from "lucide-react";
import { DEMO_FILES, fetchDemoFile } from "../api";
import type { RunParams } from "../types";

interface Props {
  busy: boolean;
  onSubmit: (params: RunParams) => void;
  onDemo: () => void;
}

const ACCEPT = ".fa,.fasta,.fna,.fq,.fastq,.gz";

// Published primer pairs (5'→3', IUPAC; inosine "I" is matched as any base).
// Each assay reads one marker region; matching uses only references for it.
const PRIMER_SETS = {
  mifish: { label: "MiFish-U (12S, fish and other vertebrates)", fwd: "GTCGGTAAAACTCGTGCCAGC", rev: "CATAGTGGGGTATCTAATCCCAGTTTG", marker: "MiFish" },
  coi: { label: "mlCOIintF / jgHCO2198 (COI, metazoa)", fwd: "GGWACWGGWTGAACWGTWTAYCCYCC", rev: "TAIACYTCIGGRTGICCRAARAAYCA", marker: "COI" },
  none: { label: "None (reads already trimmed)", fwd: "", rev: "", marker: "" },
  custom: { label: "Custom…", fwd: "", rev: "", marker: "" },
} as const;
type PrimerKey = keyof typeof PRIMER_SETS;

const MARKERS = [
  { value: "MiFish", label: "MiFish region (12S)" },
  { value: "COI", label: "COI" },
  { value: "12S", label: "12S (other regions)" },
  { value: "16S", label: "16S (cyanobacteria, amphibians)" },
  { value: "rbcL", label: "rbcL (diatoms)" },
  { value: "cytb", label: "cytb" },
  { value: "", label: "All regions (not for real samples)" },
];

const input = "mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm transition-colors duration-150 hover:border-slate-400";
const fileInput =
  "mt-1 block w-full text-sm text-slate-700 file:mr-3 file:rounded-lg file:border-0 file:bg-slate-100 file:px-3 file:py-2 file:text-sm file:font-medium file:text-ink file:transition-colors hover:file:bg-slate-200";

export default function UploadForm({ busy, onSubmit, onDemo }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [fileR2, setFileR2] = useState<File | null>(null);
  const [identity, setIdentity] = useState(0.97);
  const [speciesIdentity, setSpeciesIdentity] = useState(0.985);
  const [minAbundance, setMinAbundance] = useState(2);
  const [sampleName, setSampleName] = useState("");
  const [primerKey, setPrimerKey] = useState<PrimerKey>("mifish");
  const [fwd, setFwd] = useState<string>(PRIMER_SETS.mifish.fwd);
  const [rev, setRev] = useState<string>(PRIMER_SETS.mifish.rev);
  const [marker, setMarker] = useState<string>(PRIMER_SETS.mifish.marker);
  const [maxEe, setMaxEe] = useState(1);
  const [minLength, setMinLength] = useState(100);
  const [requirePrimers, setRequirePrimers] = useState(false);
  const [loadingDemo, setLoadingDemo] = useState(false);
  const r1Input = useRef<HTMLInputElement>(null);
  const r2Input = useRef<HTMLInputElement>(null);

  /** Load the bundled paired demo files into the form and run them for real.
   *  Falls back to the mock report when the backend cannot serve them. */
  async function runDemo() {
    setLoadingDemo(true);
    let r1: File, r2: File;
    try {
      [r1, r2] = await Promise.all([fetchDemoFile("sample_R1.fastq"), fetchDemoFile("sample_R2.fastq")]);
    } catch {
      setLoadingDemo(false);
      onDemo();
      return;
    }
    setLoadingDemo(false);
    showInInput(r1Input.current, r1);
    showInInput(r2Input.current, r2);
    setFile(r1);
    setFileR2(r2);
    choosePrimers("mifish");
    const name = sampleName.trim() || "Demo: synthetic Ganga MiFish sample (paired-end)";
    setSampleName(name);
    onSubmit({
      file: r1,
      file_r2: r2,
      identity,
      species_identity: speciesIdentity,
      min_abundance: minAbundance,
      sample_name: name,
      max_ee: maxEe,
      min_length: minLength,
      forward_primer: PRIMER_SETS.mifish.fwd,
      reverse_primer: PRIMER_SETS.mifish.rev,
      require_primers: requirePrimers,
      marker: PRIMER_SETS.mifish.marker,
    });
  }

  function choosePrimers(key: PrimerKey) {
    setPrimerKey(key);
    if (key === "custom") return;
    setFwd(PRIMER_SETS[key].fwd);
    setRev(PRIMER_SETS[key].rev);
    if (PRIMER_SETS[key].marker) setMarker(PRIMER_SETS[key].marker);
    if (key === "mifish") setSpeciesIdentity(0.985);
    else if (key === "coi") setSpeciesIdentity(0.97);
  }

  function submit(e: FormEvent) {
    e.preventDefault();
    if (!file) return;
    onSubmit({
      file,
      file_r2: fileR2 ?? undefined,
      identity,
      species_identity: speciesIdentity,
      min_abundance: minAbundance,
      sample_name: sampleName.trim() || undefined,
      max_ee: maxEe,
      min_length: minLength,
      forward_primer: fwd.trim() || undefined,
      reverse_primer: rev.trim() || undefined,
      require_primers: requirePrimers && !!fwd.trim(),
      marker: marker || undefined,
    });
  }

  const int = (v: string, min: number) => Math.max(min, Math.floor(Number(v)) || min);

  return (
    <form onSubmit={submit} className="panel enter p-5" aria-labelledby="run-h">
      <h2 id="run-h" className="text-xl font-semibold">Run a sample</h2>
      <p className="mt-1 text-sm text-slate-700">
        FASTA or FASTQ, optionally gzipped, up to 50 MB per file. Add the R2 file to merge paired-end reads.
      </p>

      <div className="mt-4 grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <div>
          <label htmlFor="file" className="block text-sm font-medium">Reads (R1 or single-end)</label>
          <input ref={r1Input} id="file" type="file" accept={ACCEPT} required onChange={(e) => setFile(e.target.files?.[0] ?? null)} className={fileInput} />
        </div>
        <div>
          <label htmlFor="file2" className="block text-sm font-medium">
            Mate reads (R2) <span className="font-normal text-slate-600">(optional)</span>
          </label>
          <input ref={r2Input} id="file2" type="file" accept={ACCEPT} onChange={(e) => setFileR2(e.target.files?.[0] ?? null)} className={fileInput} />
        </div>
        <div>
          <label htmlFor="sample" className="block text-sm font-medium">
            Sample name <span className="font-normal text-slate-600">(optional)</span>
          </label>
          <input id="sample" type="text" maxLength={120} value={sampleName} onChange={(e) => setSampleName(e.target.value)} placeholder="e.g. Ganga at Varanasi" className={input} />
        </div>
        <div>
          <label htmlFor="identity" className="block text-sm font-medium">
            OTU identity: <span className="tnum">{(identity * 100).toFixed(0)}%</span>
          </label>
          <input id="identity" type="range" min={0.8} max={1} step={0.01} value={identity} onChange={(e) => setIdentity(Number(e.target.value))} className="mt-3 w-full accent-[var(--color-accent)]" />
        </div>
      </div>

      <fieldset className="mt-5 rounded-lg border border-rule p-4">
        <legend className="px-1 text-sm font-semibold">Read clean-up</legend>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          <div className="lg:col-span-2">
            <label htmlFor="primers" className="block text-sm font-medium">Primer pair</label>
            <select id="primers" value={primerKey} onChange={(e) => choosePrimers(e.target.value as PrimerKey)} className={input}>
              {(Object.keys(PRIMER_SETS) as PrimerKey[]).map((k) => (
                <option key={k} value={k}>{PRIMER_SETS[k].label}</option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="marker" className="block text-sm font-medium">Marker region</label>
            <select id="marker" value={marker} onChange={(e) => setMarker(e.target.value)} className={input} aria-describedby="marker-help">
              {MARKERS.map((m) => (
                <option key={m.value} value={m.value}>{m.label}</option>
              ))}
            </select>
            <p id="marker-help" className="mt-1 text-xs text-slate-600">Reads are matched only against references for this region.</p>
          </div>
          <div>
            <label htmlFor="maxee" className="block text-sm font-medium">Max expected errors</label>
            <input id="maxee" type="number" min={0.1} step={0.1} value={maxEe} onChange={(e) => setMaxEe(Math.max(0.1, Number(e.target.value) || 1))} className={input} aria-describedby="maxee-help" />
            <p id="maxee-help" className="mt-1 text-xs text-slate-600">Per FASTQ read, from Phred scores.</p>
          </div>
          <div>
            <label htmlFor="minlen" className="block text-sm font-medium">Min. length (bp)</label>
            <input id="minlen" type="number" min={1} step={1} value={minLength} onChange={(e) => setMinLength(int(e.target.value, 1))} className={input} />
          </div>
          {primerKey !== "none" && (
            <>
              <div className="lg:col-span-2">
                <label htmlFor="fwd" className="block text-sm font-medium">Forward primer (5′→3′)</label>
                <input id="fwd" type="text" spellCheck={false} value={fwd} onChange={(e) => { setFwd(e.target.value.toUpperCase()); setPrimerKey("custom"); }} pattern="[ACGTURYSWKMBDHVNIacgturyswkmbdhvni]*" className={`${input} font-mono`} />
              </div>
              <div className="lg:col-span-2">
                <label htmlFor="rev" className="block text-sm font-medium">Reverse primer (5′→3′)</label>
                <input id="rev" type="text" spellCheck={false} value={rev} onChange={(e) => { setRev(e.target.value.toUpperCase()); setPrimerKey("custom"); }} pattern="[ACGTURYSWKMBDHVNIacgturyswkmbdhvni]*" className={`${input} font-mono`} />
              </div>
            </>
          )}
          <div>
            <label htmlFor="speciesid" className="block text-sm font-medium">Species-level match (%)</label>
            <input id="speciesid" type="number" min={95} max={100} step={0.5} value={+(speciesIdentity * 100).toFixed(1)} onChange={(e) => setSpeciesIdentity(Math.min(1, Math.max(0.95, (Number(e.target.value) || 97) / 100)))} className={input} aria-describedby="speciesid-help" />
            <p id="speciesid-help" className="mt-1 text-xs text-slate-600">Below this, matches are named at genus or family and get no WPA/IUCN tags.</p>
          </div>
          <div>
            <label htmlFor="minab" className="block text-sm font-medium">Min. reads per sequence</label>
            <input id="minab" type="number" min={1} step={1} value={minAbundance} onChange={(e) => setMinAbundance(int(e.target.value, 1))} className={input} aria-describedby="minab-help" />
            <p id="minab-help" className="mt-1 text-xs text-slate-600">2 drops singletons (likely sequencing noise).</p>
          </div>
          <label className="flex items-center gap-2 self-center text-sm lg:col-span-3">
            <input type="checkbox" checked={requirePrimers} disabled={!fwd.trim()} onChange={(e) => setRequirePrimers(e.target.checked)} className="h-4 w-4 accent-[var(--color-accent)]" />
            Discard reads without the forward primer
          </label>
        </div>
      </fieldset>

      <div className="mt-5 flex flex-wrap items-center gap-3">
        <button
          type="submit"
          disabled={!file || busy}
          className="inline-flex items-center gap-2 rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-white transition-[background-color,transform] duration-150 ease-[var(--ease-decel)] hover:bg-accent-strong active:scale-[0.98] disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-700"
        >
          {busy ? <FileUp aria-hidden="true" size={16} className="animate-pulse" /> : <Play aria-hidden="true" size={16} />}
          {busy ? "Running pipeline" : "Run pipeline"}
        </button>
        <button
          type="button"
          onClick={runDemo}
          disabled={busy || loadingDemo}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium transition-[background-color,transform] duration-150 ease-[var(--ease-decel)] hover:bg-slate-50 active:scale-[0.98]"
        >
          <FlaskConical aria-hidden="true" size={16} />
          {loadingDemo ? "Loading demo files" : "Run demo sample"}
        </button>
        <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-700">
          <span>Demo files:</span>
          {DEMO_FILES.map((f) => (
            <a key={f} href={`/api/demo/${f}`} download className="inline-flex items-center gap-1 font-medium text-accent underline underline-offset-2 hover:text-accent-strong">
              <Download aria-hidden="true" size={12} />
              {f}
            </a>
          ))}
        </p>
      </div>
    </form>
  );
}

/** Mirror a programmatically loaded file in the native file input so its name shows. */
function showInInput(input: HTMLInputElement | null, file: File) {
  if (!input) return;
  const dt = new DataTransfer();
  dt.items.add(file);
  input.files = dt.files;
}
