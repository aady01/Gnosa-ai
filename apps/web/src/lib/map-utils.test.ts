import { describe, expect, it } from "vitest";

import type { MapNodeOut } from "./api";
import { countDone, groupRootsByCategory, remainingHours } from "./map-utils";

function node(overrides: Partial<MapNodeOut>): MapNodeOut {
  return {
    id: "id",
    topic_key: "topic",
    title: "Topic",
    category: "behavioral",
    origin: "in_jd",
    priority: 0.5,
    priority_bucket: "medium",
    est_hours: 2,
    personal_weight: 0.5,
    confidence: 0.5,
    evidence_count: 0,
    rationale: "",
    study_tip: "",
    resources: [],
    practice_questions: [],
    notes: "",
    done: false,
    in_jd: true,
    children: [],
    ...overrides,
  };
}

describe("map utils", () => {
  it("groups roots by category in fixed order and drops empty groups", () => {
    const nodes = [
      node({ id: "b", category: "behavioral" }),
      node({ id: "d", category: "dsa" }),
      node({ id: "s", category: "system_design" }),
    ];
    const groups = groupRootsByCategory(nodes);
    expect(groups.map((group) => group.category)).toEqual([
      "dsa",
      "system_design",
      "behavioral",
    ]);
    expect(groups[0].nodes.map((item) => item.id)).toEqual(["d"]);
  });

  it("counts done and total nodes recursively", () => {
    const nodes = [
      node({
        id: "root",
        done: true,
        children: [
          node({ id: "child", done: false }),
          node({ id: "child2", done: false }),
        ],
      }),
    ];
    expect(countDone(nodes)).toEqual({ done: 1, total: 3 });
  });

  it("sums remaining hours of unfinished nodes recursively", () => {
    const nodes = [
      node({
        id: "root",
        done: true,
        est_hours: 10,
        children: [
          node({ id: "a", done: false, est_hours: 1.5 }),
          node({
            id: "b",
            done: false,
            est_hours: 2.25,
            children: [node({ id: "c", done: true, est_hours: 4 })],
          }),
        ],
      }),
    ];
    expect(remainingHours(nodes)).toBe(3.8);
  });
});
