"use client";

import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { RefreshCw, TriangleAlert } from "lucide-react";

import { MapNode } from "@/components/map-node";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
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
  const donePercent =
    progress.total > 0 ? Math.round((progress.done / progress.total) * 100) : 0;

  const mutation = useMutation({
    mutationFn: () => reResearch(map.analysis_id),
    onSuccess: (created) => {
      router.push(`/analyses/${created.id}`);
    },
  });

  return (
    <div className="space-y-7">
      {map.overview && (
        <section className="border-2 border-foreground bg-background p-5 sm:p-6">
          <p className="eyebrow text-[10px]">Overview</p>
          <p className="mt-2 max-w-[72ch] text-base leading-relaxed sm:text-lg">
            {map.overview}
          </p>
        </section>
      )}

      {warnings.length > 0 && (
        <ul className="space-y-1.5 border-2 border-foreground bg-[#ff5a1f] p-4 text-sm font-medium">
          {warnings.map((warning, index) => (
            <li key={index} className="flex items-start gap-2">
              <TriangleAlert className="mt-0.5 size-4 shrink-0" />
              <span>{warning}</span>
            </li>
          ))}
        </ul>
      )}

      <section className="border-2 border-foreground bg-background">
        <div className="flex flex-wrap items-end gap-x-6 gap-y-4 p-4 sm:p-5">
          <div className="space-y-2">
            <Label htmlFor="filter-category">Category</Label>
            <Select
              value={category}
              onValueChange={(value) =>
                setCategory(typeof value === "string" ? value : "all")
              }
            >
              <SelectTrigger id="filter-category" className="w-full sm:w-64">
                <SelectValue>
                  {(value: unknown) =>
                    typeof value === "string" && value !== "all"
                      ? (CATEGORY_LABELS[value as TopicCategory] ?? value)
                      : "All categories"
                  }
                </SelectValue>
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

          <div className="space-y-2">
            <Label htmlFor="filter-origin">Origin</Label>
            <Select
              value={origin}
              onValueChange={(value) =>
                setOrigin(typeof value === "string" ? value : "all")
              }
            >
              <SelectTrigger id="filter-origin" className="w-full sm:w-52">
                <SelectValue>
                  {(value: unknown) =>
                    ORIGIN_OPTIONS.find((item) => item.value === value)
                      ?.label ?? "All origins"
                  }
                </SelectValue>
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

          <div className="flex items-center gap-2.5 pb-3">
            <Checkbox
              id="hide-completed"
              checked={hideCompleted}
              onCheckedChange={(checked) => setHideCompleted(checked === true)}
            />
            <Label htmlFor="hide-completed">Hide completed</Label>
          </div>
        </div>
      </section>

      <section className="grid gap-0 border-2 border-foreground bg-background sm:grid-cols-[minmax(0,1fr)_auto]">
        <div className="space-y-3 border-b-2 border-foreground p-4 sm:border-r-2 sm:border-b-0 sm:p-5">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <p className="font-mono text-sm font-medium tracking-[0.04em] uppercase">
              {progress.done} of {progress.total} done, about {hours} hours left
            </p>
            <span className="font-mono text-[11px] tabular-nums text-muted-foreground">
              {donePercent}%
            </span>
          </div>
          <Progress value={donePercent} aria-label="Study progress" />
        </div>
        <div className="flex items-center p-4 sm:p-5">
          <Button
            type="button"
            variant="outline"
            disabled={mutation.isPending}
            onClick={() => mutation.mutate()}
            className="w-full"
          >
            <RefreshCw
              className={`size-3.5 ${mutation.isPending ? "animate-spin" : ""}`}
            />
            {mutation.isPending ? "Starting..." : "Re-research"}
          </Button>
        </div>
      </section>
      {mutation.error && (
        <p
          role="alert"
          className="border-2 border-foreground bg-[#ff5a1f] p-3 font-mono text-xs font-medium"
        >
          {mutation.error instanceof ApiError
            ? mutation.error.message
            : "Could not start re-research."}
        </p>
      )}

      {groups.length === 0 ? (
        <div className="border-2 border-foreground bg-background p-6">
          <p className="font-mono text-xs tracking-[0.08em] uppercase">
            No topics match these filters.
          </p>
        </div>
      ) : (
        <div className="space-y-10">
          {groups.map((group) => (
            <section key={group.category} className="space-y-4">
              <div className="flex flex-wrap items-baseline justify-between gap-2 border-b-2 border-foreground pb-1.5">
                <h3 className="display text-2xl sm:text-3xl">
                  {CATEGORY_LABELS[group.category]}
                </h3>
                <span className="font-mono text-[10px] tracking-[0.12em] text-muted-foreground uppercase">
                  {group.nodes.length}{" "}
                  {group.nodes.length === 1 ? "topic" : "topics"}
                </span>
              </div>
              <ul className="space-y-4">
                {group.nodes.map((node) => (
                  <MapNode key={node.id} node={node} mapId={map.id} />
                ))}
              </ul>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
