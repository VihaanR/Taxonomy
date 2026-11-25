import { Droplets, TriangleAlert } from "lucide-react";
import type { Report } from "../types";

function SpeciesList({ title, items }: { title: string; items: string[] }) {
  return (
    <div>
      <h4 className="text-sm font-semibold">
        {title} <span className="font-normal text-slate-600">({items.length})</span>
      </h4>
      {items.length ? (
        <ul className="mt-1 space-y-0.5 text-sm">
          {items.map((s) => (
            <li key={s}>
              <i>{s}</i>
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-1 text-sm text-slate-600">None detected.</p>
      )}
    </div>
  );
}

export default function ReportPanel({ report }: { report: Report }) {
  return (
    <section aria-labelledby="report-h" className="panel enter p-5" style={{ "--i": 9 } as React.CSSProperties}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 id="report-h" className="text-base font-semibold">Ecological synthesis</h3>
        <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs text-slate-700">
          {report.generated_by === "template" ? "Template report" : `Written by ${report.generated_by}`}
        </span>
      </div>
      <p className="mt-2 max-w-[75ch] text-sm leading-relaxed">{report.summary}</p>

      {report.alerts.length > 0 && (
        <ul className="mt-4 space-y-2" aria-label="Alerts">
          {report.alerts.map((a, i) => (
            <li
              key={a}
              className="settle flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-900"
              style={{ "--i": 4 + i } as React.CSSProperties}
            >
              <TriangleAlert aria-hidden="true" size={16} className="mt-0.5 shrink-0" />
              <span>
                <span className="sr-only">Alert: </span>
                {a}
              </span>
            </li>
          ))}
        </ul>
      )}

      <div className="mt-4 flex items-start gap-2 rounded-lg bg-slate-50 px-3 py-2 text-sm">
        <Droplets aria-hidden="true" size={16} className="mt-0.5 shrink-0 text-sky-800" />
        <p>
          <span className="font-semibold">Water quality: </span>
          {report.water_quality}
        </p>
      </div>

      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <SpeciesList title="Protected (WPA Schedule I/II)" items={report.protected_species} />
        <SpeciesList title="Threatened (IUCN CR/EN/VU)" items={report.threatened_species} />
      </div>
      {(report.possible_protected?.length ?? 0) > 0 && (
        <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-950">
          <h4 className="font-semibold">Possible protected relatives: confirm before reporting</h4>
          <p className="mt-0.5 text-xs">Matched only at genus level or above, so no legal status is assigned. Confirm with a longer or second marker.</p>
          <ul className="mt-1 list-disc pl-5">
            {(report.possible_protected ?? []).map((s) => (
              <li key={s}>{s}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
