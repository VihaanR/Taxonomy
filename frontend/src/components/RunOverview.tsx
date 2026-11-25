import type { PointerEvent } from "react";
import type { DiversityMetrics, PipelineStats, PreprocessStats } from "../types";

const nf = new Intl.NumberFormat("en-IN");

export function PipelineSummary({ stats }: { stats: PipelineStats }) {
  const assignedPct = stats.otus ? Math.round((100 * stats.assigned_otus) / stats.otus) : 0;
  const items: [string, string][] = [
    ["Reads", nf.format(stats.total_reads)],
    ["Unique sequences", nf.format(stats.unique_sequences)],
    ["OTUs", nf.format(stats.otus)],
    ["Assigned OTUs", `${nf.format(stats.assigned_otus)} (${assignedPct}%)`],
    ["Clustering", `${stats.engine === "vsearch" ? "VSEARCH" : "Python"} at ${(stats.identity * 100).toFixed(0)}%`],
    ["Runtime", `${(stats.duration_ms / 1000).toFixed(1)} s`],
  ];
  return (
    <section aria-labelledby="pipeline-h" className="panel enter p-5" style={{ "--i": 1 } as React.CSSProperties}>
      <h3 id="pipeline-h" className="text-base font-semibold">Pipeline</h3>
      <dl className="mt-3 grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-3 lg:grid-cols-6">
        {items.map(([label, value]) => (
          <div key={label}>
            <dt className="text-xs font-medium text-slate-600">{label}</dt>
            <dd className="tnum mt-0.5 text-lg font-semibold">{value}</dd>
          </div>
        ))}
      </dl>
      {stats.preprocessing && <CleanupSummary prep={stats.preprocessing} />}
      {(stats.undetectable_taxa?.length ?? 0) > 0 && (
        <details className="mt-3 border-t border-rule pt-3 text-sm">
          <summary className="cursor-pointer font-semibold">
            {stats.undetectable_taxa?.length} reference species cannot be detected with {stats.marker ? `the ${stats.marker} region` : "any region"}
          </summary>
          <p className="mt-1 text-xs text-slate-700">The library has no {stats.marker ?? ""} reference for them, so their absence here says nothing about the river. They need a different assay.</p>
          <p className="mt-1 text-xs italic text-slate-700">{stats.undetectable_taxa?.join(", ")}</p>
        </details>
      )}
    </section>
  );
}

function CleanupSummary({ prep }: { prep: PreprocessStats }) {
  const unit = prep.paired ? "pairs" : "reads";
  const steps: [string, number][] = [
    ...(prep.paired ? ([["merged", prep.merged_pairs], ["did not merge", prep.unmerged_pairs]] as [string, number][]) : []),
    ["primers trimmed", prep.primers_trimmed],
    ["reverse-strand reoriented", prep.reoriented],
    ["no primer, discarded", prep.primer_missing_discarded],
    ["low quality, discarded", prep.quality_discarded],
    ["too short or ambiguous, discarded", prep.length_discarded],
  ];
  const pct = prep.input_reads ? Math.round((100 * prep.passed) / prep.input_reads) : 0;
  return (
    <div className="mt-4 border-t border-rule pt-3 text-sm">
      <p>
        <span className="font-semibold">Clean-up: </span>
        <span className="tnum">{nf.format(prep.passed)}</span> of <span className="tnum">{nf.format(prep.input_reads)}</span> {unit} passed ({pct}%)
      </p>
      <ul className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-700">
        {steps
          .filter(([, n]) => n > 0)
          .map(([label, n]) => (
            <li key={label}>
              <span className="tnum font-semibold text-ink">{nf.format(n)}</span> {label}
            </li>
          ))}
      </ul>
      {prep.notes.map((note) => (
        <p key={note} role="status" className="mt-2 rounded-lg bg-amber-50 px-3 py-1.5 text-xs text-amber-900">
          {note}
        </p>
      ))}
    </div>
  );
}

const METRICS: { key: keyof DiversityMetrics; name: string; explain: string; digits: number }[] = [
  { key: "observed", name: "Observed richness", explain: "OTUs detected in this sample (S_obs).", digits: 0 },
  { key: "chao1", name: "Chao1", explain: "Estimated true richness, extrapolated from singleton and doubleton OTUs.", digits: 1 },
  { key: "shannon", name: "Shannon H′", explain: "Diversity from richness and evenness. Higher is more diverse.", digits: 2 },
  { key: "simpson", name: "Simpson 1−D", explain: "Probability that two random reads belong to different OTUs.", digits: 3 },
  { key: "pielou", name: "Pielou J′", explain: "Evenness: 0 when one OTU dominates, 1 when all are equal.", digits: 3 },
];

const MAX_TILT = 5;

function tilt(e: PointerEvent<HTMLDivElement>) {
  if (e.pointerType !== "mouse") return;
  const r = e.currentTarget.getBoundingClientRect();
  const x = (e.clientX - r.left) / r.width - 0.5;
  const y = (e.clientY - r.top) / r.height - 0.5;
  e.currentTarget.style.setProperty("--ry", `${(x * MAX_TILT * 2).toFixed(2)}deg`);
  e.currentTarget.style.setProperty("--rx", `${(-y * MAX_TILT * 2).toFixed(2)}deg`);
}

function untilt(e: PointerEvent<HTMLDivElement>) {
  e.currentTarget.style.setProperty("--rx", "0deg");
  e.currentTarget.style.setProperty("--ry", "0deg");
}

export function DiversityCards({ diversity }: { diversity: DiversityMetrics }) {
  return (
    <section aria-labelledby="div-h" className="enter" style={{ "--i": 2 } as React.CSSProperties}>
      <h3 id="div-h" className="mb-2 text-base font-semibold">Alpha diversity</h3>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
        {METRICS.map((m, i) => {
          const v = diversity[m.key];
          return (
            <div key={m.key} className="enter" style={{ "--i": 2 + i } as React.CSSProperties}>
              <div onPointerMove={tilt} onPointerLeave={untilt} className="panel tilt h-full p-4 hover:shadow-lg">
                <div className="text-sm font-medium text-slate-600">{m.name}</div>
                <div className="tnum mt-1 text-[28px] leading-tight font-semibold">{v === null ? "n/a" : v.toFixed(m.digits)}</div>
                <p className="mt-1.5 text-xs leading-normal text-slate-600">{v === null && m.key === "chao1" ? "Not estimable: singletons were filtered out (min. reads per sequence above 1)." : m.explain}</p>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
