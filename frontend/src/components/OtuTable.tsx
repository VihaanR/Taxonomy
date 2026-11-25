import { useMemo, useState } from "react";
import type { OTU } from "../types";
import { groupColor, groupLabel } from "../palette";
import { BioindicatorBadge, IucnBadge, WpaBadge } from "./Badges";

type SortKey = "abundance" | "identity" | "taxon";

const PAGE = 25;

export default function OtuTable({ otus }: { otus: OTU[] }) {
  const [sortKey, setSortKey] = useState<SortKey>("abundance");
  const [desc, setDesc] = useState(true);
  const [showAll, setShowAll] = useState(false);
  const [assignedOnly, setAssignedOnly] = useState(false);

  const rows = useMemo(() => {
    const filtered = assignedOnly ? otus.filter((o) => o.hit.taxon) : otus;
    const sorted = [...filtered].sort((a, b) => {
      const d =
        sortKey === "abundance"
          ? a.abundance - b.abundance
          : sortKey === "identity"
            ? a.hit.identity - b.hit.identity
            : (a.hit.taxon ?? "~").localeCompare(b.hit.taxon ?? "~");
      return desc ? -d : d;
    });
    return sorted;
  }, [otus, sortKey, desc, assignedOnly]);

  const visible = showAll ? rows : rows.slice(0, PAGE);

  function sortBy(key: SortKey) {
    if (key === sortKey) setDesc(!desc);
    else {
      setSortKey(key);
      setDesc(key !== "taxon");
    }
  }

  function header(key: SortKey, label: string, align = "text-left") {
    const active = sortKey === key;
    return (
      <th scope="col" className={`px-3 py-2 ${align}`} aria-sort={active ? (desc ? "descending" : "ascending") : "none"}>
        <button type="button" onClick={() => sortBy(key)} className="font-semibold hover:underline focus-visible:outline-2 focus-visible:outline-blue-700">
          {label} <span aria-hidden="true">{active ? (desc ? "↓" : "↑") : "↕"}</span>
        </button>
      </th>
    );
  }

  return (
    <section aria-labelledby="otu-h" className="panel enter" style={{ "--i": 10 } as React.CSSProperties}>
      <div className="flex flex-wrap items-center justify-between gap-2 p-5 pb-3">
        <h3 id="otu-h" className="text-base font-semibold">OTUs <span className="font-normal text-slate-600">({rows.length})</span></h3>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={assignedOnly} onChange={(e) => setAssignedOnly(e.target.checked)} className="accent-blue-700" />
          Assigned only
        </label>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="border-y border-slate-200 bg-slate-50 text-xs text-slate-700">
            <tr>
              <th scope="col" className="px-3 py-2 text-left font-semibold">OTU</th>
              {header("taxon", "Taxon")}
              <th scope="col" className="px-3 py-2 text-left font-semibold">Group</th>
              {header("abundance", "Reads", "text-right")}
              {header("identity", "Identity", "text-right")}
              <th scope="col" className="px-3 py-2 text-left font-semibold">WPA</th>
              <th scope="col" className="px-3 py-2 text-left font-semibold">IUCN</th>
              <th scope="col" className="px-3 py-2 text-left font-semibold">Endemic region</th>
              <th scope="col" className="px-3 py-2 text-left font-semibold">Indicator</th>
            </tr>
          </thead>
          <tbody>
            {visible.map((o, i) => (
              <tr key={o.id} className={`enter border-b border-slate-100 ${o.hit.wpa_schedule === "I" ? "bg-violet-50/60" : ""}`} style={{ "--i": Math.min(i, 8) } as React.CSSProperties}>
                <td className="px-3 py-2 font-mono text-xs text-slate-600">{o.id}</td>
                <td className="px-3 py-2">
                  {o.hit.taxon ? (
                    <>
                      <TaxonName name={o.hit.taxon} rank={o.hit.rank ?? "species"} />
                      {o.hit.common_name && <div className="text-xs text-slate-600">{o.hit.common_name}</div>}
                      {o.hit.rank && o.hit.rank !== "species" && (
                        <div className="text-xs text-slate-600">
                          {o.hit.rank}-level match{o.hit.closest_species && <>, closest <i>{o.hit.closest_species}</i></>}
                          {o.hit.closest_protected && <span className="ml-1 rounded bg-amber-100 px-1 font-semibold text-amber-900">protected relative: confirm</span>}
                        </div>
                      )}
                    </>
                  ) : (
                    <span className="text-slate-500">Unassigned</span>
                  )}
                </td>
                <td className="px-3 py-2">
                  <span className="inline-flex items-center gap-1.5">
                    <span aria-hidden="true" className="inline-block h-2.5 w-2.5 rounded-sm" style={{ background: groupColor(o.hit.group) }} />
                    {o.hit.taxon && !o.hit.group ? "Unknown" : groupLabel(o.hit.group)}
                  </span>
                </td>
                <td className="px-3 py-2 text-right tnum">
                  {o.abundance.toLocaleString("en-IN")}
                  <div className="text-xs text-slate-500">{(o.relative_abundance * 100).toFixed(1)}%</div>
                </td>
                <td className="px-3 py-2 text-right tnum">{(o.hit.identity * 100).toFixed(1)}%</td>
                <td className="px-3 py-2">
                  <WpaBadge schedule={o.hit.wpa_schedule} />
                  {o.hit.status_verified === false && <span className="ml-1 text-xs text-slate-600">unverified</span>}
                </td>
                <td className="px-3 py-2">
                  {o.hit.taxon ? <IucnBadge status={o.hit.iucn} /> : <span className="text-xs text-slate-500">—</span>}
                  {o.hit.taxon && o.hit.status_verified === false && <span className="ml-1 text-xs text-slate-600">unverified</span>}
                </td>
                <td className="px-3 py-2 text-xs">{o.hit.endemic && o.hit.region ? o.hit.region : <span className="text-slate-500">—</span>}</td>
                <td className="px-3 py-2"><BioindicatorBadge value={o.hit.bioindicator} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length > PAGE && (
        <div className="p-3 text-center">
          <button type="button" onClick={() => setShowAll(!showAll)} className="text-sm font-medium text-blue-800 hover:underline">
            {showAll ? "Show fewer" : `Show all ${rows.length} OTUs`}
          </button>
        </div>
      )}
    </section>
  );
}

/** Italicise genus and species names; "sp." marks a genus-level identification. */
function TaxonName({ name, rank }: { name: string; rank: string }) {
  if (rank === "species") return <i>{name}</i>;
  if (rank === "genus") return <><i>{name}</i> sp.</>;
  return <>{name}</>;
}
