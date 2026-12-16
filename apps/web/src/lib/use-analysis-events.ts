"use client";

import { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import {
  analysisEventsUrl,
  getAnalysis,
  type AnalysisOut,
  type ProgressEvent,
} from "./api";

export interface AnalysisEventsState {
  event: ProgressEvent | null;
  analysis: AnalysisOut | undefined;
  loading: boolean;
  error: Error | null;
  polling: boolean;
}

const TERMINAL = new Set(["succeeded", "failed"]);

export function useAnalysisEvents(analysisId: string): AnalysisEventsState {
  const queryClient = useQueryClient();
  const [event, setEvent] = useState<ProgressEvent | null>(null);
  const [fallback, setFallback] = useState(false);

  const analysisQuery = useQuery({
    queryKey: ["analysis", analysisId],
    queryFn: () => getAnalysis(analysisId),
    refetchInterval: (query) => {
      if (!fallback) return false;
      const data = query.state.data;
      if (data && TERMINAL.has(data.status)) return false;
      return 2000;
    },
  });

  useEffect(() => {
    if (typeof EventSource === "undefined") {
      const timer = setTimeout(() => setFallback(true), 0);
      return () => clearTimeout(timer);
    }
    let closed = false;
    const source = new EventSource(analysisEventsUrl(analysisId));

    const handleProgress = (message: MessageEvent<string>) => {
      try {
        const data = JSON.parse(message.data) as ProgressEvent;
        setEvent(data);
        if (TERMINAL.has(data.status)) {
          setFallback(false);
          source.close();
          void queryClient.invalidateQueries({
            queryKey: ["analysis", analysisId],
          });
        }
      } catch {
        // ignore malformed events; polling fallback covers it
      }
    };

    source.addEventListener("progress", handleProgress as EventListener);
    source.onerror = () => {
      if (closed) return;
      source.close();
      setFallback(true);
    };

    return () => {
      closed = true;
      source.removeEventListener("progress", handleProgress as EventListener);
      source.close();
    };
  }, [analysisId, queryClient]);

  const status = event?.status ?? analysisQuery.data?.status;
  useEffect(() => {
    if (status && TERMINAL.has(status)) {
      void queryClient.invalidateQueries({
        queryKey: ["analysis", analysisId],
      });
    }
  }, [status, analysisId, queryClient]);

  return {
    event,
    analysis: analysisQuery.data,
    loading: analysisQuery.isLoading,
    error: analysisQuery.error instanceof Error ? analysisQuery.error : null,
    polling: fallback,
  };
}
