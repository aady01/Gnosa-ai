"use client";

import Link from "next/link";
import { use, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, ArrowUpRight } from "lucide-react";

import { ProgressPanel } from "@/components/progress-panel";
import { ResumeFeedback } from "@/components/resume-feedback";
import { RevisionMap } from "@/components/revision-map";
import { buttonVariants } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { getMap } from "@/lib/api";
import { useAnalysisEvents } from "@/lib/use-analysis-events";

function BackLink() {
  return (
    <Link
      href="/#analyze"
      className="eyebrow inline-flex items-center gap-1.5 underline decoration-2 underline-offset-4"
    >
      <ArrowLeft className="size-3.5" />
      New analysis
    </Link>
  );
}

export function AnalysisView({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { event, analysis, loading, error } = useAnalysisEvents(id);
  const status = event?.status ?? analysis?.status;

  const mapId = analysis?.map_id ?? null;
  const mapQuery = useQuery({
    queryKey: ["map", mapId],
    queryFn: () => getMap(mapId as string),
    enabled: Boolean(mapId),
  });

  const progressEvent = useMemo(() => {
    if (event) return event;
    if (!analysis) return null;
    return {
      analysis_id: analysis.id,
      status: analysis.status,
      stage: analysis.stage,
      progress: analysis.progress,
      message: `Status: ${analysis.status}`,
      at: analysis.created_at,
    };
  }, [event, analysis]);

  if (error) {
    return (
      <main className="mx-auto max-w-[1200px] px-4 py-10 sm:px-6">
        <div className="hard-shadow border-2 border-foreground bg-background p-6 sm:p-10">
          <p className="eyebrow text-[10px]">Error</p>
          <h1 className="display mt-2 text-4xl sm:text-6xl">
            That link did not load.
          </h1>
          <p
            role="alert"
            className="mt-5 border-2 border-foreground bg-[#ff5a1f] p-3 font-mono text-xs font-medium"
          >
            {error.message}
          </p>
          <Link href="/" className={buttonVariants({ className: "mt-6" })}>
            Back to new analysis
            <ArrowUpRight className="size-4" />
          </Link>
        </div>
      </main>
    );
  }

  if (loading && !analysis && !event) {
    return (
      <main className="mx-auto max-w-[1200px] px-4 py-10 sm:px-6">
        <div className="hard-shadow border-2 border-foreground bg-background p-6 sm:p-10">
          <p className="eyebrow text-[10px]">Loading</p>
          <h1 className="display mt-2 text-4xl sm:text-6xl">
            Loading analysis...
          </h1>
          <div className="progress-stripes mt-6 h-4 w-full border-2 border-foreground" />
        </div>
      </main>
    );
  }

  if (status === "queued" || status === "running" || status === undefined) {
    return (
      <main className="mx-auto max-w-[1300px] px-4 py-8 sm:px-6 sm:py-10">
        <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="eyebrow text-[10px]">Analysis</p>
            <h1 className="display mt-1 text-5xl leading-[0.86] sm:text-7xl">
              Building your
              <br />
              revision map.
            </h1>
          </div>
          <BackLink />
        </div>
        <ProgressPanel event={progressEvent} />
      </main>
    );
  }

  if (status === "failed") {
    return (
      <main className="mx-auto max-w-[1200px] px-4 py-10 sm:px-6">
        <div className="hard-shadow border-2 border-foreground bg-background p-6 sm:p-10">
          <p className="eyebrow text-[10px]">Analysis</p>
          <h1 className="display mt-2 text-5xl leading-[0.86] sm:text-7xl">
            Analysis failed.
          </h1>
          <p
            role="alert"
            className="mt-5 border-2 border-foreground bg-[#ff5a1f] p-3 font-mono text-xs font-medium"
          >
            {analysis?.error ?? "The analysis could not be completed."}
          </p>
          <Link
            href="/#analyze"
            className={buttonVariants({ className: "mt-6" })}
          >
            Start a new analysis
            <ArrowUpRight className="size-4" />
          </Link>
        </div>
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-[1440px] px-4 py-8 sm:px-6 sm:py-10">
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow text-[10px]">Analysis complete</p>
          <h1 className="display mt-1 text-5xl leading-[0.86] sm:text-7xl">
            Your preparation
            <br />
            plan.
          </h1>
        </div>
        <BackLink />
      </div>

      <Tabs defaultValue="map">
        <TabsList>
          <TabsTrigger value="map">Revision map</TabsTrigger>
          <TabsTrigger value="feedback">Resume feedback</TabsTrigger>
        </TabsList>
        <TabsContent value="map" className="mt-1">
          {mapQuery.isLoading && (
            <div className="border-2 border-foreground bg-background p-5">
              <p className="font-mono text-xs tracking-[0.08em] uppercase">
                Loading map...
              </p>
              <div className="progress-stripes mt-4 h-3 w-full border-2 border-foreground" />
            </div>
          )}
          {mapQuery.error && (
            <p
              role="alert"
              className="border-2 border-foreground bg-[#ff5a1f] p-3 font-mono text-xs font-medium"
            >
              Could not load the map.
            </p>
          )}
          {mapQuery.data && (
            <RevisionMap key={mapQuery.data.id} map={mapQuery.data} />
          )}
        </TabsContent>
        <TabsContent value="feedback" className="mt-1">
          {analysis?.gap_analysis ? (
            <ResumeFeedback gap={analysis.gap_analysis} />
          ) : (
            <div className="border-2 border-foreground bg-background p-5">
              <p className="font-mono text-xs tracking-[0.08em] uppercase">
                No resume feedback available.
              </p>
            </div>
          )}
        </TabsContent>
      </Tabs>
    </main>
  );
}
