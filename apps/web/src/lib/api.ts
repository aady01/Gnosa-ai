import { env } from "./env";
import type { components } from "./api-types";

export type AnalysisCreate = components["schemas"]["AnalysisCreate"];
export type AnalysisOut = components["schemas"]["AnalysisOut"];
export type AnalysisStatus = components["schemas"]["AnalysisStatus"];
export type GapAnalysis = components["schemas"]["GapAnalysis"];
export type MapOut = components["schemas"]["MapOut"];
export type MapNodeOut = components["schemas"]["MapNodeOut"];
export type MapNodePatch = components["schemas"]["MapNodePatch"];
export type ResumeOut = components["schemas"]["ResumeOut"];

export interface ProgressEvent {
  analysis_id: string;
  status: AnalysisStatus;
  stage: string | null;
  progress: number;
  message: string;
  at: string;
}

export interface CreatedAnalysis {
  id: string;
  status: AnalysisStatus;
}

export class ApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${env.apiUrl}${path}`, init);
  } catch {
    throw new ApiError("network_error", "Could not reach the API.", 0);
  }
  if (!response.ok) {
    let code = "request_failed";
    let message = `Request failed with status ${response.status}.`;
    try {
      const body: unknown = await response.json();
      const error = (body as { error?: { code?: unknown; message?: unknown } })
        ?.error;
      if (typeof error?.code === "string") code = error.code;
      if (typeof error?.message === "string") message = error.message;
    } catch {
      // keep generic message
    }
    throw new ApiError(code, message, response.status);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export function uploadResume(file: File): Promise<ResumeOut> {
  const form = new FormData();
  form.append("file", file);
  return request<ResumeOut>("/v1/resumes", { method: "POST", body: form });
}

export function deleteResume(id: string): Promise<void> {
  return request<void>(`/v1/resumes/${id}`, { method: "DELETE" });
}

export function createAnalysis(body: AnalysisCreate): Promise<CreatedAnalysis> {
  return request<CreatedAnalysis>("/v1/analyses", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export function getAnalysis(id: string): Promise<AnalysisOut> {
  return request<AnalysisOut>(`/v1/analyses/${id}`);
}

export function getMap(id: string): Promise<MapOut> {
  return request<MapOut>(`/v1/maps/${id}`);
}

export function patchNode(
  id: string,
  patch: MapNodePatch,
): Promise<MapNodeOut> {
  return request<MapNodeOut>(`/v1/map-nodes/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patch),
  });
}

export function reResearch(analysisId: string): Promise<CreatedAnalysis> {
  return request<CreatedAnalysis>(`/v1/analyses/${analysisId}/re-research`, {
    method: "POST",
  });
}

export function analysisEventsUrl(analysisId: string): string {
  return `${env.apiUrl}/v1/analyses/${analysisId}/events`;
}
