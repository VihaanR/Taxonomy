import { Droplets, Scale, TriangleAlert } from "lucide-react";
import type { Bioindicator, IUCNStatus, WPASchedule } from "../types";

const IUCN_STYLE: Record<IUCNStatus, string> = {
  CR: "bg-red-700 text-white",
  EN: "bg-orange-700 text-white",
  VU: "bg-amber-300 text-amber-950",
  NT: "bg-lime-200 text-lime-950",
  LC: "bg-emerald-100 text-emerald-900",
  DD: "bg-slate-200 text-slate-800",
  NE: "bg-slate-100 text-slate-600",
};

const IUCN_NAME: Record<IUCNStatus, string> = {
  CR: "Critically Endangered",
  EN: "Endangered",
  VU: "Vulnerable",
  NT: "Near Threatened",
  LC: "Least Concern",
  DD: "Data Deficient",
  NE: "Not Evaluated",
};

const base = "settle inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-xs font-semibold whitespace-nowrap";
const none = (
  <span className="text-xs text-slate-500">
    <span aria-hidden="true">—</span>
    <span className="sr-only">none</span>
  </span>
);

export function IucnBadge({ status }: { status: IUCNStatus }) {
  return (
    <span className={`${base} ${IUCN_STYLE[status]}`} title={`IUCN Red List: ${IUCN_NAME[status]}`}>
      {status}
      <span className="sr-only"> — {IUCN_NAME[status]}</span>
    </span>
  );
}

export function WpaBadge({ schedule }: { schedule: WPASchedule }) {
  if (schedule === "none") return none;
  if (schedule === "I")
    return (
      <span className={`${base} bg-violet-800 text-white shadow-[0_0_0_2px_#ddd6fe]`} title="Wildlife (Protection) Act Schedule I — highest protection">
        <Scale aria-hidden="true" size={12} strokeWidth={2.25} /> Sch. I
      </span>
    );
  return (
    <span className={`${base} border border-violet-300 bg-violet-50 text-violet-900`} title={`Wildlife (Protection) Act Schedule ${schedule}`}>
      Sch. {schedule}
    </span>
  );
}

export function BioindicatorBadge({ value }: { value: Bioindicator }) {
  if (value === "none") return none;
  if (value === "eutrophic")
    return (
      <span className={`${base} bg-yellow-100 text-yellow-900`}>
        <TriangleAlert aria-hidden="true" size={12} strokeWidth={2.25} /> Eutrophic
      </span>
    );
  return (
    <span className={`${base} bg-sky-100 text-sky-900`}>
      <Droplets aria-hidden="true" size={12} strokeWidth={2.25} /> Clean water
    </span>
  );
}
