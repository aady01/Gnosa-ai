"use client";

import Link from "next/link";
import { use, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";

import { ProgressPanel } from "@/components/progress-panel";
import { ResumeFeedback } from "@/components/resume-feedback";
import { RevisionMap } from "@/components/revision-map";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { getMap } from "@/lib/api";
import { useAnalysisEvents } from "@/lib/use-analysis-events";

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
      <main className="space-y-4">
        <p role="alert" className="text-destructive">
          {error.message}
        </p>
        <Link href="/" className="underline">
          Back to new analysis
        </Link>
      </main>
    );
  }

  if (loading && !analysis && !event) {
    return <p className="text-sm text-muted-foreground">Loading...</p>;
  }

  if (status === "queued" || status === "running" || status === undefined) {
    return (
      <main className="space-y-4">
        <h1 className="text-2xl font-semibold tracking-tight">
          Building your revision map
        </h1>
        <ProgressPanel event={progressEvent} />
      </main>
    );
  }

  if (status === "failed") {
    return (
      <main className="space-y-4">
        <h1 className="text-2xl font-semibold tracking-tight">
          Analysis failed
        </h1>
        <p role="alert" className="text-destructive">
          {analysis?.error ?? "The analysis could not be completed."}
        </p>
        <Link href="/" className="text-sm underline">
          Start a new analysis
        </Link>
      </main>
    );
  }

  return (
    <main className="space-y-4">
      <h1 className="text-2xl font-semibold tracking-tight">
        Your preparation plan
      </h1>
      <Tabs defaultValue="map">
        <TabsList>
          <TabsTrigger value="map">Revision map</TabsTrigger>
          <TabsTrigger value="feedback">Resume feedback</TabsTrigger>
        </TabsList>
        <TabsContent value="map">
          {mapQuery.isLoading && (
            <p className="text-sm text-muted-foreground">Loading map...</p>
          )}
          {mapQuery.error && (
            <p role="alert" className="text-sm text-destructive">
              Could not load the map.
            </p>
          )}
          {mapQuery.data && (
            <RevisionMap key={mapQuery.data.id} map={mapQuery.data} />
          )}
        </TabsContent>
        <TabsContent value="feedback">
          {analysis?.gap_analysis ? (
            <ResumeFeedback gap={analysis.gap_analysis} />
          ) : (
            <p className="text-sm text-muted-foreground">
              No resume feedback available.
            </p>
          )}
        </TabsContent>
      </Tabs>
    </main>
  );
}
