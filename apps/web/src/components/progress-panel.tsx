"use client";

import { Check } from "lucide-react";

import { Progress } from "@/components/ui/progress";
import type { ProgressEvent } from "@/lib/api";

const STAGES = [
  { key: "parse_inputs", label: "Parse inputs" },
  { key: "gap_analysis", label: "Gap analysis" },
  { key: "research", label: "Research" },
  { key: "infer_topics", label: "Infer topics" },
  { key: "build_map", label: "Build map" },
  { key: "verify", label: "Verify" },
] as const;

const STAGE_LABELS: Record<string, string> = {
  parse_inputs: "Reading your resume and the job description",
  gap_analysis: "Comparing your resume with the role",
  research: "Gathering recent interview reports",
  infer_topics: "Inferring likely interview topics",
  build_map: "Building your revision map",
  verify: "Verifying links and evidence",
};

export function ProgressPanel({ event }: { event: ProgressEvent | null }) {
  const stageKey = event?.stage ?? null;
  const currentIndex = stageKey
    ? STAGES.findIndex((item) => item.key === stageKey)
    : -1;
  const stage = stageKey ? (STAGE_LABELS[stageKey] ?? stageKey) : "Starting";
  const progress = Math.min(100, Math.max(0, event?.progress ?? 0));
  const message = event?.message ?? "Queued for processing";

  return (
    <div className="hard-shadow border-2 border-foreground bg-background">
      <div className="grid gap-0 md:grid-cols-[minmax(0,1fr)_minmax(0,0.85fr)]">
        <div className="space-y-6 border-b-2 border-foreground p-5 sm:p-8 md:border-r-2 md:border-b-0">
          <div className="flex items-center justify-between gap-3">
            <span className="eyebrow inline-flex items-center gap-2 text-[10px]">
              <span
                aria-hidden="true"
                className="live-blink inline-block h-2.5 w-2.5 border-2 border-foreground bg-[#ff5a1f]"
              />
              In progress
            </span>
            <span className="font-mono text-[11px] tracking-[0.1em] text-muted-foreground uppercase">
              Stage {Math.max(1, currentIndex + 1)} / 6
            </span>
          </div>

          <div className="flex items-end gap-4">
            <p className="display text-7xl leading-none tabular-nums sm:text-8xl">
              {progress}
              <span className="text-3xl sm:text-4xl">%</span>
            </p>
          </div>

          <Progress value={progress} aria-label="Analysis progress" />

          <div className="space-y-2">
            <h2 className="display text-3xl leading-[0.9] sm:text-4xl">
              {stage}
            </h2>
            <p
              aria-live="polite"
              className="font-mono text-xs leading-relaxed tracking-[0.03em] text-muted-foreground"
            >
              {message}
            </p>
          </div>
        </div>

        <div className="flex flex-col p-5 sm:p-8">
          <p className="eyebrow border-b-2 border-foreground pb-2 text-[10px]">
            Pipeline
          </p>
          <ol className="mt-3 flex flex-1 flex-col">
            {STAGES.map((item, index) => {
              const state =
                currentIndex > index
                  ? "done"
                  : currentIndex === index
                    ? "active"
                    : "upcoming";
              return (
                <li
                  key={item.key}
                  className={`flex items-center justify-between gap-3 border-b border-foreground/25 py-2.5 font-mono text-xs tracking-[0.04em] uppercase last:border-b-0 ${
                    state === "upcoming" ? "text-muted-foreground" : ""
                  }`}
                >
                  <span className="flex items-center gap-2.5">
                    <span
                      aria-hidden="true"
                      className={`flex size-5 shrink-0 items-center justify-center border-2 border-foreground ${
                        state === "done"
                          ? "bg-foreground text-[#22d3e6]"
                          : state === "active"
                            ? "bg-[#ff5a1f] text-foreground"
                            : "bg-transparent"
                      }`}
                    >
                      {state === "done" ? (
                        <Check className="size-3 stroke-[3]" />
                      ) : state === "active" ? (
                        <span className="live-blink block size-1.5 bg-foreground" />
                      ) : (
                        <span className="block size-1.5 bg-foreground/30" />
                      )}
                    </span>
                    <span className="text-[13px] font-medium">
                      {item.label}
                    </span>
                  </span>
                  <span className="text-[10px] tracking-[0.12em]">
                    {state === "done"
                      ? "Done"
                      : state === "active"
                        ? "Now"
                        : "Queued"}
                  </span>
                </li>
              );
            })}
          </ol>
        </div>
      </div>
    </div>
  );
}
