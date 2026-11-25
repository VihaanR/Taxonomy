import { useMemo } from "react";
import type { IUCNStatus, OTU } from "../types";
import { BLUE_RAMP, GROUP_ORDER, groupLabel } from "../palette";

const COLS: { key: IUCNStatus | "unassessed"; label: string }[] = [
  { key: "CR", label: "CR" },
  { key: "EN", label: "EN" },
  { key: "VU", label: "VU" },
  { key: "NT", label: "NT" },
  { key: "LC", label: "LC" },
  { key: "unassessed", label: "DD / NE" },
];

/** Read share by taxonomic group × IUCN status: where the threatened biomass sits. */
export default function Heatmap({ otus }: { otus: OTU[] }) {
  const { rows, total, max } = useMemo(() => {
    const cells = new Map<string, number>();
    let total = 0;
    for (const o of otus) {
      const row = o.hit.taxon ? (o.hit.group ?? "unknown") : "unassigned";
      const col = o.hit.taxon && !["DD", "NE"].includes(o.hit.iucn) ? o.hit.iucn : "unassessed";
      const key = `${row}|${col}`;
      cells.set(key, (cells.get(key) ?? 0) + o.abundance);
      total += o.abundance;
    }
    const present = new Set([...cells.keys()].map((k) => k.split("|")[0]));
    const order = [...GROUP_ORDER, "unknown", "unassigned"].filter((g) => present.has(g));
    const rows = order.map((g) => ({ group: g, values: COLS.map((c) => cells.get(`${g}|${c.key}`) ?? 0) }));
    return { rows, total, max: Math.max(1, ...cells.values()) };
  }, [otus]);

  // Log scale so rare-but-threatened taxa stay visible next to dominant ones.
  const step = (v: number) => Math.min(BLUE_RAMP.length - 1, Math.floor((Math.log1p(v) / Math.log1p(max)) * BLUE_RAMP.length));
  const fill = (v: number) => (v === 0 ? "#f8fafc" : BLUE_RAMP[step(v)]);
  // Ink text on steps 0-3, white from step 4 (#2370cd): both keep >= 4.5:1 contrast.
  const dark = (v: number) => v > 0 && step(v) >= 4;
  const pct = (v: number) => (total ? (100 * v) / total : 0);

  return (
    <section aria-labelledby="heat-h" className="panel enter p-5" style={{ "--i": 8 } as React.CSSProperties}>
      <h3 id="heat-h" className="text-base font-semibold">Abundance by group and IUCN status</h3>
      <p className="text-sm text-slate-700">Share of reads; darker = more reads (log scale).</p>
      <div className="mt-3 overflow-x-auto">
        <table className="w-full border-separate text-xs" style={{ borderSpacing: 2 }}>
          <caption className="sr-only">Percentage of reads in each taxonomic group by IUCN Red List category</caption>
          <thead>
            <tr>
              <th scope="col" className="text-left font-semibold text-slate-700">Group</th>
              {COLS.map((c) => (
                <th key={c.key} scope="col" className="px-1 font-semibold text-slate-700">{c.label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.group}>
                <th scope="row" className="pr-2 text-left font-medium whitespace-nowrap">
                  {r.group === "unassigned" ? "Unassigned" : groupLabel(r.group)}
                </th>
                {r.values.map((v, i) => (
                  <td
                    key={COLS[i].key}
                    title={`${groupLabel(r.group)} · ${COLS[i].label}: ${v.toLocaleString("en-IN")} reads (${pct(v).toFixed(1)}%)`}
                    className={`h-9 min-w-12 rounded text-center font-mono tabular-nums ${dark(v) ? "text-white" : "text-ink"}`}
                    style={{ background: fill(v) }}
                  >
                    {v === 0 ? <span className="text-slate-300">·</span> : `${pct(v) < 0.1 ? "<0.1" : pct(v).toFixed(1)}%`}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
