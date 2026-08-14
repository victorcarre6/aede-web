import { Music2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { DownloadTab } from "./components/DownloadTab";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { SettingsTab } from "./components/SettingsTab";
import { Tabs } from "./components/Tabs";
import { Pill } from "./components/ui";
import { api } from "./lib/api";
import { applyEvent, isActive, seedJob } from "./lib/downloads";
import type { Queue } from "./lib/downloads";
import { connectEvents } from "./lib/sse";
import type { ConnState } from "./lib/sse";
import type { Health, RecommendationSeed } from "./lib/types";

type TabValue = "download" | "settings";

const TAB_ITEMS: { value: TabValue; label: string }[] = [
  { value: "download", label: "Download" },
  { value: "settings", label: "Settings" },
];

const CONN_TONE: Record<ConnState, "success" | "warning" | "neutral"> = {
  open: "success",
  connecting: "warning",
  closed: "neutral",
};

const CONN_LABEL: Record<ConnState, string> = {
  open: "live",
  connecting: "connecting…",
  closed: "offline",
};

export function App() {
  const [tab, setTab] = useState<TabValue>("download");
  const [queue, setQueue] = useState<Queue>({});
  const [conn, setConn] = useState<ConnState>("connecting");
  const [readyJobs, setReadyJobs] = useState<Set<string>>(new Set());
  const [health, setHealth] = useState<Health | null>(null);
  const [recommendationSeed, setRecommendationSeed] =
    useState<RecommendationSeed | null>(null);

  const refreshHealth = useCallback(() => {
    api.health().then(setHealth).catch(() => setHealth(null));
  }, []);

  useEffect(() => {
    refreshHealth();
  }, [refreshHealth]);

  // Single SSE connection for the whole app lifetime.
  useEffect(() => {
    return connectEvents({
      onState: setConn,
      onEvent: (event) => {
        if (event.type === "song_update") {
          setQueue((q) => applyEvent(q, event));
        } else if (
          event.type === "job_update" &&
          event.result_ready === true &&
          typeof event.job_id === "string"
        ) {
          setReadyJobs((jobs) => new Set(jobs).add(event.job_id as string));
        } else if (
          event.type === "download_completed" &&
          typeof event.title === "string" &&
          typeof event.artist === "string"
        ) {
          setRecommendationSeed({
            title: event.title,
            artist: event.artist,
            album: typeof event.album === "string" ? event.album : "",
            cover_url:
              typeof event.cover_url === "string" ? event.cover_url : null,
          });
        }
      },
    });
  }, []);

  const startJob = useCallback(async (queries: string[], name?: string) => {
    const job = await api.createJob(queries, name);
    setQueue((q) => seedJob(q, job));
  }, []);

  const clearFinished = useCallback(() => {
    setQueue((q) => {
      const next: Queue = {};
      for (const [url, item] of Object.entries(q)) {
        if (isActive(item.status)) next[url] = item;
      }
      return next;
    });
  }, []);

  const downloadsDisabled = health != null && !health.downloader_ready;

  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground">
      <header className="sticky top-0 z-20 border-b border-border bg-background/80 backdrop-blur">
        <div className="mx-auto flex w-full max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2">
            <div className="flex size-8 items-center justify-center rounded-lg bg-brand text-brand-foreground">
              <Music2 className="size-4" />
            </div>
            <span className="font-semibold">Aede</span>
          </div>
          <div className="flex items-center gap-2">
            {downloadsDisabled && <Pill tone="warning">downloads off</Pill>}
            <Pill tone={CONN_TONE[conn]}>
              <span className="inline-flex items-center gap-1.5">
                <span
                  className={
                    "size-1.5 rounded-full " +
                    (conn === "open"
                      ? "bg-success"
                      : conn === "connecting"
                        ? "bg-warning"
                        : "bg-muted-foreground")
                  }
                />
                {CONN_LABEL[conn]}
              </span>
            </Pill>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-6 py-6">
        <Tabs<TabValue>
          items={TAB_ITEMS}
          value={tab}
          onValueChange={setTab}
          theme="pill"
          className="mb-5"
        />

        <ErrorBoundary key={tab}>
          {tab === "download" && (
            <DownloadTab
              queue={queue}
              recommendationSeed={recommendationSeed}
              downloaderReady={!!health?.downloader_ready}
              readyJobs={readyJobs}
              onStartJob={startJob}
              onClearFinished={clearFinished}
              onResultConsumed={(jobId) =>
                setReadyJobs((jobs) => {
                  const next = new Set(jobs);
                  next.delete(jobId);
                  return next;
                })
              }
            />
          )}
          {tab === "settings" && (
            <SettingsTab health={health} onAfterSave={refreshHealth} />
          )}
        </ErrorBoundary>
      </main>

    </div>
  );
}
