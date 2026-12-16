"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import type { ProgressEvent } from "@/lib/api";

const STAGE_LABELS: Record<string, string> = {
  parse_inputs: "Reading your resume and the job description",
  gap_analysis: "Comparing your resume with the role",
  research: "Gathering recent interview reports",
  infer_topics: "Inferring likely interview topics",
  build_map: "Building your revision map",
  verify: "Verifying links and evidence",
};

export function ProgressPanel({ event }: { event: ProgressEvent | null }) {
  const stage = event?.stage
    ? (STAGE_LABELS[event.stage] ?? event.stage)
    : "Starting";
  const progress = event?.progress ?? 0;
  const message = event?.message ?? "Queued for processing";

  return (
    <Card>
      <CardHeader>
        <CardTitle>{stage}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <Progress value={progress} aria-label="Analysis progress" />
        <p aria-live="polite" className="text-sm text-muted-foreground">
          {message}
        </p>
        <p className="text-xs text-muted-foreground">{progress}%</p>
      </CardContent>
    </Card>
  );
}
