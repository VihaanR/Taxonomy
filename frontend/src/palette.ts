// Reference categorical palette (light mode), fixed slot order — CVD-validated for
// adjacent marks. Colour follows the entity (group), never its rank.
const SLOTS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];

const GROUP_ORDER = ["fish", "mammal", "reptile", "cyanobacteria", "diatom", "amphibian", "invertebrate"];

export const UNASSIGNED = "#9ca3af";
export const MIXED = "#cbd5e1";

export function groupColor(group: string | null | undefined): string {
  if (!group) return UNASSIGNED;
  const i = GROUP_ORDER.indexOf(group);
  return i >= 0 ? SLOTS[i] : SLOTS[7];
}

export function groupLabel(group: string | null | undefined): string {
  if (!group) return "Unassigned";
  return group.charAt(0).toUpperCase() + group.slice(1);
}

export { GROUP_ORDER };

// Sequential blue ramp, light -> dark (steps 100..700).
export const BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"];
