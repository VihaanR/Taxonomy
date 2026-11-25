import { useMemo, useState } from "react";
import { hierarchy, partition, type HierarchyRectangularNode } from "d3-hierarchy";
import { arc } from "d3-shape";
import type { OTU } from "../types";
import { GROUP_ORDER, MIXED, groupColor, groupLabel } from "../palette";

interface Node {
  name: string;
  group: string | null; // null = unassigned; "mixed" when descendants differ
  value?: number;
  children?: Node[];
}

const SIZE = 360;
const RADIUS = SIZE / 2;

function buildTree(otus: OTU[]): Node {
  const root: Node = { name: "All reads", group: "mixed", children: [] };
  for (const o of otus) {
    // Assigned taxa without a taxa.csv row have no lineage: keep them assigned.
    const path = !o.hit.taxon ? ["Unassigned"] : o.hit.lineage.length ? o.hit.lineage : ["Unknown lineage", o.hit.taxon];
    const group = o.hit.taxon ? (o.hit.group ?? "unknown") : null;
    let node = root;
    for (const rank of path) {
      node.children ??= [];
      let child = node.children.find((c) => c.name === rank);
      if (!child) {
        child = { name: rank, group, children: [] };
        node.children.push(child);
      } else if (child.group !== group) {
        child.group = "mixed";
      }
      node = child;
    }
    node.value = (node.value ?? 0) + o.abundance;
  }
  liftInternalValues(root);
  return root;
}

/** A node that ends one lineage but continues another would lose its own reads
 *  (d3 sums leaves only), so move them onto an explicit "(unresolved)" leaf. */
function liftInternalValues(node: Node) {
  if (!node.children?.length) return;
  if (node.value) {
    node.children.push({ name: `${node.name} (unresolved)`, group: node.group, value: node.value });
    node.value = undefined;
  }
  node.children.forEach(liftInternalValues);
}

type Rect = HierarchyRectangularNode<Node>;

export default function Sunburst({ otus }: { otus: OTU[] }) {
  const [hover, setHover] = useState<Rect | null>(null);

  const { nodes, total } = useMemo(() => {
    const root = hierarchy(buildTree(otus))
      .sum((d) => (d.children?.length ? 0 : (d.value ?? 0)))
      .sort((a, b) => (b.value ?? 0) - (a.value ?? 0));
    const laidOut = partition<Node>().size([2 * Math.PI, RADIUS])(root);
    return { nodes: laidOut.descendants().filter((d) => d.depth > 0), total: root.value ?? 0 };
  }, [otus]);

  const depth = Math.max(1, ...nodes.map((n) => n.depth));
  const ring = (RADIUS - 40) / depth;
  const arcGen = arc<Rect>()
    .startAngle((d) => d.x0)
    .endAngle((d) => d.x1)
    .padAngle(0.004)
    .innerRadius((d) => 40 + (d.depth - 1) * ring)
    .outerRadius((d) => 40 + d.depth * ring - 1);

  const groupsPresent = [...GROUP_ORDER.filter((g) => otus.some((o) => o.hit.taxon && o.hit.group === g))];
  const hasUnassigned = otus.some((o) => !o.hit.taxon);
  const hasUnknown = otus.some((o) => o.hit.taxon && !GROUP_ORDER.includes(o.hit.group ?? ""));
  const pct = (v: number) => (total ? `${((100 * v) / total).toFixed(1)}%` : "0%");

  const color = (n: Rect) => (n.data.group === "mixed" ? MIXED : groupColor(n.data.group));
  const topLevel = nodes.filter((n) => n.depth === 1);
  const description = `Sunburst of read abundance by taxonomic lineage. ${topLevel
    .map((n) => `${n.data.name}: ${pct(n.value ?? 0)}`)
    .join("; ")}.`;

  return (
    <section aria-labelledby="sun-h" className="panel enter p-5" style={{ "--i": 7 } as React.CSSProperties}>
      <h3 id="sun-h" className="text-base font-semibold">Taxonomic composition</h3>
      <p className="text-sm text-slate-600">Rings go kingdom → species, sized by reads.</p>
      <div className="relative mx-auto mt-3" style={{ width: SIZE, maxWidth: "100%" }}>
        <svg viewBox={`${-RADIUS} ${-RADIUS} ${SIZE} ${SIZE}`} role="img" aria-label={description} className="reveal-radial w-full">
          {nodes.map((n, i) => (
            <path
              key={i}
              d={arcGen(n) ?? undefined}
              fill={color(n)}
              stroke="#fff"
              strokeWidth={1}
              opacity={hover && !isRelated(hover, n) ? 0.35 : 1}
              onMouseEnter={() => setHover(n)}
              onMouseLeave={() => setHover(null)}
            />
          ))}
          <text textAnchor="middle" className="fill-slate-900 text-[11px] font-semibold" dy="-0.2em">
            {hover ? truncate(hover.data.name, 16) : "All reads"}
          </text>
          <text textAnchor="middle" className="fill-slate-600 font-mono text-[11px]" dy="1.1em">
            {hover ? pct(hover.value ?? 0) : total.toLocaleString("en-IN")}
          </text>
        </svg>
      </div>
      <ul className="mt-3 flex flex-wrap justify-center gap-x-4 gap-y-1 text-xs text-slate-700" aria-label="Legend">
        {groupsPresent.map((g) => (
          <li key={g} className="flex items-center gap-1.5">
            <span aria-hidden="true" className="h-2.5 w-2.5 rounded-sm" style={{ background: groupColor(g) }} />
            {groupLabel(g)}
          </li>
        ))}
        {hasUnknown && (
          <li className="flex items-center gap-1.5">
            <span aria-hidden="true" className="h-2.5 w-2.5 rounded-sm" style={{ background: groupColor("unknown") }} />
            Other group
          </li>
        )}
        {hasUnassigned && (
          <li className="flex items-center gap-1.5">
            <span aria-hidden="true" className="h-2.5 w-2.5 rounded-sm" style={{ background: groupColor(null) }} />
            Unassigned
          </li>
        )}
        <li className="flex items-center gap-1.5">
          <span aria-hidden="true" className="h-2.5 w-2.5 rounded-sm" style={{ background: MIXED }} />
          Mixed (higher ranks)
        </li>
      </ul>
    </section>
  );
}

function isRelated(a: Rect, b: Rect): boolean {
  return a.ancestors().includes(b) || b.ancestors().includes(a);
}

function truncate(s: string, n: number) {
  return s.length > n ? `${s.slice(0, n - 1)}…` : s;
}
