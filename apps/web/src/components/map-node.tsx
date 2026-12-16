"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";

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
      className="underline underline-offset-2"
    >
      {children}
    </a>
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
    <li className="rounded-md border p-3" data-depth={depth}>
      <div className="flex flex-wrap items-start gap-3">
        <Checkbox
          id={checkboxId}
          checked={node.done}
          onCheckedChange={(checked) =>
            mutation.mutate({ done: checked === true })
          }
          aria-label={`Mark ${node.title} as done`}
        />
        <div className="flex-1 space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <Label htmlFor={checkboxId} className="text-base font-medium">
              {node.title}
            </Label>
            <Badge variant="outline">{node.priority_bucket}</Badge>
            {node.in_jd && <Badge>In JD</Badge>}
            {node.evidence_count > 0 && (
              <Badge variant="secondary">
                Reported by {node.evidence_count} sources
              </Badge>
            )}
            {isInferred && <Badge variant="outline">Inferred</Badge>}
          </div>
          <p className="text-xs text-muted-foreground">
            About {node.est_hours.toFixed(1)} h · confidence{" "}
            {Math.round(node.confidence * 100)}%
          </p>
          {saveError && (
            <p role="alert" className="text-xs text-destructive">
              {saveError}
            </p>
          )}
          <Button
            type="button"
            variant="ghost"
            size="sm"
            aria-expanded={open}
            aria-controls={panelId}
            onClick={() => setOpen((value) => !value)}
          >
            {open ? "Hide details" : "Show details"}
          </Button>
        </div>
      </div>

      {open && (
        <div id={panelId} className="mt-3 space-y-4 border-t pt-3">
          {node.rationale && (
            <div>
              <h4 className="text-sm font-medium">Why this matters</h4>
              <p className="text-sm text-muted-foreground">{node.rationale}</p>
            </div>
          )}
          {node.study_tip && (
            <div>
              <h4 className="text-sm font-medium">Study tip</h4>
              <p className="text-sm text-muted-foreground">{node.study_tip}</p>
            </div>
          )}

          <div>
            <h4 className="text-sm font-medium">Practice questions</h4>
            {node.practice_questions.length === 0 ? (
              <p className="text-sm text-muted-foreground">None yet.</p>
            ) : (
              <ul className="list-disc space-y-1 pl-5 text-sm">
                {node.practice_questions.map((question, index) => (
                  <li key={`${question.evidence_id}-${index}`}>
                    {question.text}{" "}
                    <span className="text-xs text-muted-foreground">
                      (
                      <ExternalLink url={question.source_url}>
                        source
                      </ExternalLink>
                      , {question.reported_date ?? "date unknown"})
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div>
            <h4 className="text-sm font-medium">Resources</h4>
            {node.resources.length === 0 ? (
              <p className="text-sm text-muted-foreground">None yet.</p>
            ) : (
              <ul className="list-disc space-y-1 pl-5 text-sm">
                {node.resources.map((resource, index) => (
                  <li key={`${resource.url}-${index}`}>
                    <ExternalLink url={resource.url}>
                      {resource.title}
                    </ExternalLink>{" "}
                    <span className="text-xs text-muted-foreground">
                      ({resource.kind})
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
              onChange={(event) => handleNotesChange(event.target.value)}
            />
            <p className="text-xs text-muted-foreground" aria-live="polite">
              {saved ? "Saved" : ""}
            </p>
          </div>
        </div>
      )}

      {node.children && node.children.length > 0 && (
        <ul className="mt-3 space-y-3 border-l pl-4">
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
