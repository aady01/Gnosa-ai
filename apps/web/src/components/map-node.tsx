"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ChevronDown, ChevronUp } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  ApiError,
  patchNode,
  type MapNodeOut,
  type MapNodePatch,
  type MapOut,
} from "@/lib/api";
import { updateNodeInTree } from "@/lib/map-utils";
import { isSafeUrl } from "@/lib/url";

interface MapNodeProps {
  node: MapNodeOut;
  mapId: string;
  depth?: number;
}

const PRIORITY_VARIANT: Record<
  string,
  "default" | "secondary" | "outline" | "ghost"
> = {
  high: "secondary",
  medium: "default",
  low: "outline",
};

const PRIORITY_LABEL: Record<string, string> = {
  high: "High priority",
  medium: "Medium priority",
  low: "Low priority",
};

function ExternalLink({
  url,
  children,
}: {
  url: string;
  children: React.ReactNode;
}) {
  if (!isSafeUrl(url)) {
    return <span>{children}</span>;
  }
  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      className="font-medium underline decoration-2 underline-offset-2 hover:bg-[#ff5a1f]"
    >
      {children}
    </a>
  );
}

function DetailHeading({ children }: { children: React.ReactNode }) {
  return (
    <h4 className="eyebrow border-b border-foreground/25 pb-1 text-[10px]">
      {children}
    </h4>
  );
}

export function MapNode({ node, mapId, depth = 0 }: MapNodeProps) {
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const [draft, setDraft] = useState<{ nodeId: string; value: string } | null>(
    null,
  );
  const [saved, setSaved] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const checkboxId = `node-done-${node.id}`;
  const panelId = `node-panel-${node.id}`;

  const notes = draft?.nodeId === node.id ? draft.value : node.notes;

  useEffect(() => {
    return () => {
      if (timer.current) clearTimeout(timer.current);
    };
  }, []);

  const mutation = useMutation({
    mutationFn: (patch: MapNodePatch) => patchNode(node.id, patch),
    onMutate: async (patch) => {
      await queryClient.cancelQueries({ queryKey: ["map", mapId] });
      const previous = queryClient.getQueryData<MapOut>(["map", mapId]);
      if (previous) {
        queryClient.setQueryData<MapOut>(["map", mapId], {
          ...previous,
          nodes: updateNodeInTree(previous.nodes, node.id, {
            done: patch.done ?? undefined,
            notes: patch.notes ?? undefined,
          }),
        });
      }
      return { previous };
    },
    onError: (error, _patch, context) => {
      if (context?.previous) {
        queryClient.setQueryData(["map", mapId], context.previous);
      }
      setSaveError(
        error instanceof ApiError ? error.message : "Could not save changes.",
      );
    },
    onSuccess: (_data, patch) => {
      setSaveError(null);
      if (patch.notes !== undefined) setSaved(true);
    },
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: ["map", mapId] });
    },
  });

  function handleNotesChange(value: string) {
    setDraft({ nodeId: node.id, value });
    setSaved(false);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      mutation.mutate({ notes: value });
    }, 800);
  }

  const isInferred = !node.in_jd && node.evidence_count === 0;

  return (
    <li
      className={`border-2 border-foreground transition-shadow hover:shadow-[5px_5px_0_#111] ${
        node.done ? "bg-[#a9eef8]" : "bg-background"
      }`}
      data-depth={depth}
    >
      <div className="flex items-start gap-3 p-4 sm:gap-4 sm:p-5">
        <Checkbox
          id={checkboxId}
          checked={node.done}
          onCheckedChange={(checked) =>
            mutation.mutate({ done: checked === true })
          }
          aria-label={`Mark ${node.title} as done`}
          className="mt-1"
        />
        <div className="min-w-0 flex-1 space-y-3">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <Label
                htmlFor={checkboxId}
                className={`cursor-pointer font-sans text-base leading-snug font-semibold tracking-normal normal-case sm:text-lg ${
                  node.done ? "line-through decoration-2" : ""
                }`}
              >
                {node.title}
              </Label>
            </div>
            <div className="flex flex-wrap items-center gap-1.5">
              <Badge
                variant={PRIORITY_VARIANT[node.priority_bucket] ?? "outline"}
              >
                {PRIORITY_LABEL[node.priority_bucket] ?? node.priority_bucket}
              </Badge>
              {node.in_jd && <Badge>In JD</Badge>}
              {node.evidence_count > 0 && (
                <Badge variant="secondary">
                  Reported by {node.evidence_count}{" "}
                  {node.evidence_count === 1 ? "source" : "sources"}
                </Badge>
              )}
              {isInferred && <Badge variant="outline">Inferred</Badge>}
            </div>
          </div>

          <p className="font-mono text-[11px] tracking-[0.04em] text-muted-foreground uppercase">
            About {node.est_hours.toFixed(1)} h · confidence{" "}
            {Math.round(node.confidence * 100)}%
          </p>

          {saveError && (
            <p
              role="alert"
              className="border-2 border-foreground bg-[#ff5a1f] p-2 font-mono text-[11px] font-medium"
            >
              {saveError}
            </p>
          )}

          <Button
            type="button"
            variant="outline"
            size="sm"
            aria-expanded={open}
            aria-controls={panelId}
            onClick={() => setOpen((value) => !value)}
          >
            {open ? (
              <ChevronUp className="size-3.5" />
            ) : (
              <ChevronDown className="size-3.5" />
            )}
            {open ? "Hide details" : "Show details"}
          </Button>
        </div>
      </div>

      {open && (
        <div
          id={panelId}
          className="space-y-6 border-t-2 border-foreground bg-[#f4fdff] p-4 sm:p-5"
        >
          {node.rationale && (
            <div className="space-y-2">
              <DetailHeading>Why this matters</DetailHeading>
              <p className="max-w-[72ch] text-sm leading-relaxed sm:text-base">
                {node.rationale}
              </p>
            </div>
          )}
          {node.study_tip && (
            <div className="space-y-2 border-2 border-foreground bg-[#ff5a1f] p-3.5">
              <p className="eyebrow text-[10px]">Study tip</p>
              <p className="max-w-[72ch] text-sm leading-relaxed sm:text-base">
                {node.study_tip}
              </p>
            </div>
          )}

          <div className="space-y-2">
            <DetailHeading>Practice questions</DetailHeading>
            {node.practice_questions.length === 0 ? (
              <p className="text-sm text-muted-foreground">None yet.</p>
            ) : (
              <ul className="space-y-3">
                {node.practice_questions.map((question, index) => (
                  <li
                    key={`${question.evidence_id}-${index}`}
                    className="space-y-1 border-b border-foreground/20 pb-3 last:border-b-0 last:pb-0"
                  >
                    <p className="text-sm leading-relaxed sm:text-base">
                      {question.text}
                    </p>
                    <p className="font-mono text-[10px] tracking-[0.06em] text-muted-foreground uppercase">
                      <ExternalLink url={question.source_url}>
                        Source
                      </ExternalLink>{" "}
                      · {question.reported_date ?? "date unknown"}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="space-y-2">
            <DetailHeading>Resources</DetailHeading>
            {node.resources.length === 0 ? (
              <p className="text-sm text-muted-foreground">None yet.</p>
            ) : (
              <ul className="space-y-2">
                {node.resources.map((resource, index) => (
                  <li
                    key={`${resource.url}-${index}`}
                    className="flex flex-wrap items-baseline gap-2 text-sm"
                  >
                    <ExternalLink url={resource.url}>
                      {resource.title}
                    </ExternalLink>
                    <span className="border border-foreground px-1.5 py-0.5 font-mono text-[10px] tracking-[0.08em] uppercase">
                      {resource.kind}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor={`notes-${node.id}`}>Notes</Label>
            <Textarea
              id={`notes-${node.id}`}
              rows={3}
              value={notes}
              placeholder="Your notes for this topic..."
              onChange={(event) => handleNotesChange(event.target.value)}
            />
            <p
              className="font-mono text-[10px] tracking-[0.12em] text-muted-foreground uppercase"
              aria-live="polite"
            >
              {saved ? "Saved" : ""}
            </p>
          </div>
        </div>
      )}

      {node.children && node.children.length > 0 && (
        <ul className="space-y-3 border-t-2 border-foreground p-4 pl-6 sm:pl-10">
          {node.children.map((child) => (
            <MapNode
              key={child.id}
              node={child}
              mapId={mapId}
              depth={depth + 1}
            />
          ))}
        </ul>
      )}
    </li>
  );
}
