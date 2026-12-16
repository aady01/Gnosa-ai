import type { MapNodeOut } from "./api";

export const CATEGORY_ORDER = [
  "cs_fundamentals",
  "dsa",
  "system_design",
  "low_level_design",
  "modern_ai",
  "company_specific",
  "role_specific",
  "behavioral",
] as const;

export type TopicCategory = (typeof CATEGORY_ORDER)[number];

export const CATEGORY_LABELS: Record<TopicCategory, string> = {
  cs_fundamentals: "CS fundamentals",
  dsa: "Data structures & algorithms",
  system_design: "System design",
  low_level_design: "Low-level design",
  modern_ai: "Modern AI",
  company_specific: "Company specific",
  role_specific: "Role specific",
  behavioral: "Behavioral",
};

export interface CategoryGroup {
  category: TopicCategory;
  nodes: MapNodeOut[];
}

export function groupRootsByCategory(nodes: MapNodeOut[]): CategoryGroup[] {
  const groups: CategoryGroup[] = CATEGORY_ORDER.map((category) => ({
    category,
    nodes: [],
  }));
  const byCategory = new Map(groups.map((group) => [group.category, group]));
  for (const node of nodes) {
    const group = byCategory.get(node.category);
    if (group) group.nodes.push(node);
  }
  return groups.filter((group) => group.nodes.length > 0);
}

export function flattenNodes(nodes: MapNodeOut[]): MapNodeOut[] {
  const result: MapNodeOut[] = [];
  const visit = (node: MapNodeOut) => {
    result.push(node);
    for (const child of node.children ?? []) visit(child);
  };
  for (const node of nodes) visit(node);
  return result;
}

export function countDone(nodes: MapNodeOut[]): {
  done: number;
  total: number;
} {
  const all = flattenNodes(nodes);
  return {
    done: all.filter((node) => node.done).length,
    total: all.length,
  };
}

export function remainingHours(nodes: MapNodeOut[]): number {
  const total = flattenNodes(nodes)
    .filter((node) => !node.done)
    .reduce((sum, node) => sum + node.est_hours, 0);
  return Math.round(total * 10) / 10;
}

export function updateNodeInTree(
  nodes: MapNodeOut[],
  id: string,
  patch: Partial<Pick<MapNodeOut, "done" | "notes">>,
): MapNodeOut[] {
  return nodes.map((node) => {
    if (node.id === id) return { ...node, ...patch };
    if (!node.children?.length) return node;
    return {
      ...node,
      children: updateNodeInTree(node.children, id, patch),
    };
  });
}

export function filterNodeTree(
  nodes: MapNodeOut[],
  keep: (node: MapNodeOut) => boolean,
): MapNodeOut[] {
  const result: MapNodeOut[] = [];
  for (const node of nodes) {
    const children = filterNodeTree(node.children ?? [], keep);
    if (keep(node) || children.length > 0) {
      result.push({ ...node, children });
    }
  }
  return result;
}
