/** Typed HTTP client for the Aede backend. Pure — no React. */

import type {
  Health,
  Job,
  Options,
  Recommendations,
  RecommendationSeed,
  ResolveResp,
  Settings,
  Song,
} from "./types";

const BASE = "/api";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body?.detail) detail = body.detail;
    } catch {
      /* non-JSON error body */
    }
    throw new Error(detail || `Request failed (${res.status})`);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => req<Health>("/health"),
  options: () => req<Options>("/options"),

  search: (q: string) =>
    req<Song[]>(`/search?q=${encodeURIComponent(q)}`),

  resolve: (query: string) =>
    req<ResolveResp>("/resolve", {
      method: "POST",
      body: JSON.stringify({ query }),
    }),

  recommendations: (seed: RecommendationSeed) =>
    req<Recommendations>(
      `/recommendations?title=${encodeURIComponent(seed.title)}` +
        `&artist=${encodeURIComponent(seed.artist)}` +
        `&album=${encodeURIComponent(seed.album)}`,
    ),

  createJob: (queries: string[], name?: string) =>
    req<Job>("/jobs", {
      method: "POST",
      body: JSON.stringify({ queries, name: name ?? null }),
    }),

  getSettings: () => req<Settings>("/settings"),
  putSettings: (settings: Settings) =>
    req<Settings>("/settings", {
      method: "PUT",
      body: JSON.stringify(settings),
    }),
  resultUrl: (jobId: string) => `${BASE}/jobs/${encodeURIComponent(jobId)}/result`,
};
