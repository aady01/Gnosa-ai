"use client";

import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";
import { useMutation } from "@tanstack/react-query";

import { MapNode } from "@/components/map-node";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { ApiError, reResearch, type MapOut } from "@/lib/api";
import {
  CATEGORY_LABELS,
  CATEGORY_ORDER,
  countDone,
  filterNodeTree,
  groupRootsByCategory,
  remainingHours,
  type TopicCategory,
} from "@/lib/map-utils";

const ORIGIN_OPTIONS = [
  { value: "all", label: "All origins" },
  { value: "in_jd", label: "In JD" },
  { value: "reported_in_interviews", label: "Reported" },
  { value: "inferred_from_role", label: "Inferred" },
] as const;

export function RevisionMap({ map }: { map: MapOut }) {
  const router = useRouter();
  const [category, setCategory] = useState("all");
  const [origin, setOrigin] = useState("all");
  const [hideCompleted, setHideCompleted] = useState(false);

  const warnings = useMemo(() => {
    const value = map.summary?.warnings;
    return Array.isArray(value)
      ? value.filter((item): item is string => typeof item === "string")
      : [];
  }, [map.summary]);

  const filtered = useMemo(
    () =>
      filterNodeTree(map.nodes, (node) => {
        if (category !== "all" && node.category !== category) return false;
        if (origin !== "all" && node.origin !== origin) return false;
        if (hideCompleted && node.done) return false;
        return true;
      }),
    [map.nodes, category, origin, hideCompleted],
  );
  const groups = useMemo(() => groupRootsByCategory(filtered), [filtered]);
  const progress = useMemo(() => countDone(map.nodes), [map.nodes]);
  const hours = useMemo(() => remainingHours(map.nodes), [map.nodes]);

  const mutation = useMutation({
    mutationFn: () => reResearch(map.analysis_id),
    onSuccess: (created) => {
      router.push(`/analyses/${created.id}`);
    },
  });

  return (
    <div className="space-y-4">
      {map.overview && <p className="text-sm">{map.overview}</p>}
      {warnings.length > 0 && (
        <ul className="list-disc space-y-1 rounded-md border border-amber-300 bg-amber-50 p-3 pl-7 text-sm text-amber-900">
          {warnings.map((warning, index) => (
            <li key={index}>{warning}</li>
          ))}
        </ul>
      )}

      <div className="flex flex-wrap items-end gap-4">
        <div className="space-y-1">
          <Label htmlFor="filter-category">Category</Label>
          <Select
            value={category}
            onValueChange={(value) =>
              setCategory(typeof value === "string" ? value : "all")
            }
          >
            <SelectTrigger id="filter-category" className="w-56">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All categories</SelectItem>
              {CATEGORY_ORDER.map((item) => (
                <SelectItem key={item} value={item}>
                  {CATEGORY_LABELS[item as TopicCategory]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-1">
          <Label htmlFor="filter-origin">Origin</Label>
          <Select
            value={origin}
            onValueChange={(value) =>
              setOrigin(typeof value === "string" ? value : "all")
            }
          >
            <SelectTrigger id="filter-origin" className="w-44">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {ORIGIN_OPTIONS.map((item) => (
                <SelectItem key={item.value} value={item.value}>
                  {item.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="flex items-center gap-2 pb-1">
          <Checkbox
            id="hide-completed"
            checked={hideCompleted}
            onCheckedChange={(checked) => setHideCompleted(checked === true)}
          />
          <Label htmlFor="hide-completed">Hide completed</Label>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-medium">
          {progress.done} of {progress.total} done, about {hours} hours left
        </p>
        <Button
          type="button"
          variant="outline"
          disabled={mutation.isPending}
          onClick={() => mutation.mutate()}
        >
          {mutation.isPending ? "Starting..." : "Re-research"}
        </Button>
      </div>
      {mutation.error && (
        <p role="alert" className="text-sm text-destructive">
          {mutation.error instanceof ApiError
            ? mutation.error.message
            : "Could not start re-research."}
        </p>
      )}

      {groups.length === 0 ? (
        <Card>
          <CardContent className="py-6 text-sm text-muted-foreground">
            No topics match these filters.
          </CardContent>
        </Card>
      ) : (
        groups.map((group) => (
          <section key={group.category} className="space-y-2">
            <h3 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground">
              {CATEGORY_LABELS[group.category]}
            </h3>
            <ul className="space-y-3">
              {group.nodes.map((node) => (
                <MapNode key={node.id} node={node} mapId={map.id} />
              ))}
            </ul>
          </section>
        ))
      )}
    </div>
  );
}
