"use client";

import { Fragment, useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { useDictionary } from "@/lib/i18n-client";
import { formatJobType, JobStatus } from "@/components/jobs/RecentJobs";
import { ApiError, apiFetch, authHeaders } from "@/lib/api";
import { clearAuthSession, getStoredToken } from "@/lib/auth";
import type { BillingSummary, DownloadUrlResponse, JobEventRead, JobRead, VideoRead } from "@/types/api";

const VIDEO_PAGE_SIZE = 20;
const VIDEO_STATUSES = ["all", "processing", "done", "failed"] as const;

export default function HistoryPage() {
  const router = useRouter();
  const dict = useDictionary();
  const [videos, setVideos] = useState<VideoRead[]>([]);
  const [jobs, setJobs] = useState<JobRead[]>([]);
  const [jobEvents, setJobEvents] = useState<Record<string, JobEventRead[]>>({});
  const [plan, setPlan] = useState("free");
  const [previewUrls, setPreviewUrls] = useState<Record<string, string>>({});
  const [statusFilter, setStatusFilter] = useState<(typeof VIDEO_STATUSES)[number]>("all");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isLoadingMore, setIsLoadingMore] = useState(false);

  const loadHistory = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }

    try {
      const [videoHistory, jobHistory, billingSummary] = await Promise.all([
        apiFetch<VideoRead[]>(buildVideoHistoryPath(statusFilter, 0), {
          headers: authHeaders(token),
        }),
        apiFetch<JobRead[]>("/api/v1/jobs", {
          headers: authHeaders(token),
        }),
        apiFetch<BillingSummary>("/api/v1/billing/summary", {
          headers: authHeaders(token),
        }),
      ]);
      setVideos(videoHistory);
      setJobs(jobHistory);
      setPlan(billingSummary.plan);
      setError(null);
    } catch (caughtError) {
      if (caughtError instanceof ApiError && caughtError.status === 401) {
        clearAuthSession();
        router.push("/login");
        return;
      }
      setError(caughtError instanceof Error ? caughtError.message : "Unable to load history.");
    } finally {
      setIsLoading(false);
    }
  }, [router, statusFilter]);

  useEffect(() => {
    const initialLoad = window.setTimeout(() => void loadHistory(), 0);
    const interval = window.setInterval(() => void loadHistory(), 7000);
    return () => {
      window.clearTimeout(initialLoad);
      window.clearInterval(interval);
    };
  }, [loadHistory]);

  async function downloadVideo(videoId: string) {
    const result = await getVideoDownloadUrl(videoId);
    if (result) {
      window.open(result.download_url, "_blank", "noopener,noreferrer");
    }
  }

  async function previewVideo(videoId: string) {
    if (previewUrls[videoId]) {
      return;
    }

    const result = await getVideoDownloadUrl(videoId);
    if (result) {
      setPreviewUrls((current) => ({ ...current, [videoId]: result.download_url }));
    }
  }

  async function getVideoDownloadUrl(videoId: string): Promise<DownloadUrlResponse | null> {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return null;
    }

    try {
      return await apiFetch<DownloadUrlResponse>(`/api/v1/videos/${videoId}/download-url`, {
        headers: authHeaders(token),
      });
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Download URL failed.");
      return null;
    }
  }

  async function retryJob(jobId: string) {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }

    try {
      const job = await apiFetch<JobRead>(`/api/v1/jobs/${jobId}/retry`, {
        method: "POST",
        headers: authHeaders(token),
      });
      setJobs((current) => current.map((currentJob) => (currentJob.id === job.id ? job : currentJob)));
      setError(null);
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Retry failed.");
    }
  }

  async function toggleJobEvents(jobId: string) {
    if (jobEvents[jobId]) {
      setJobEvents((current) => {
        const next = { ...current };
        delete next[jobId];
        return next;
      });
      return;
    }

    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }

    try {
      const events = await apiFetch<JobEventRead[]>(`/api/v1/jobs/${jobId}/events`, {
        headers: authHeaders(token),
      });
      setJobEvents((current) => ({ ...current, [jobId]: events }));
      setError(null);
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Unable to load job events.");
    }
  }

  async function loadMoreVideos() {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }

    try {
      setIsLoadingMore(true);
      const nextVideos = await apiFetch<VideoRead[]>(
        buildVideoHistoryPath(statusFilter, videos.length),
        {
          headers: authHeaders(token),
        },
      );
      setVideos((current) => [...current, ...nextVideos]);
      setError(null);
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Unable to load more videos.");
    } finally {
      setIsLoadingMore(false);
    }
  }

  return (
    <main className="space-y-6">
      <section className="rounded-3xl border border-slate-200 bg-white/80 p-8 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">{dict.common.history}</p>
        <h1 className="mt-3 text-4xl font-black text-slate-950">
          {dict.dashboard.historyTitle}
        </h1>
        <p className="mt-3 max-w-2xl text-slate-600">
          {dict.dashboard.historyDesc}
        </p>
      </section>

      {error ? (
        <section className="rounded-3xl border border-red-100 bg-red-50 p-5 font-semibold text-red-700">
          {error}
        </section>
      ) : null}

      <section className="rounded-3xl border border-slate-200 bg-white/85 p-6 shadow-sm">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">{dict.dashboard.videos}</p>
            <h2 className="mt-2 text-2xl font-black text-slate-950">{dict.dashboard.videoHistory}</h2>
          </div>
          <div className="flex flex-wrap gap-3">
            <select
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value as typeof statusFilter)}
              className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none ring-teal-600 focus:ring-2"
            >
              {VIDEO_STATUSES.map((status) => (
                <option key={status} value={status}>
                  {status === "all" ? dict.dashboard.allStatuses : status}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={() => void loadHistory()}
              className="rounded-full border border-slate-300 px-5 py-3 text-sm font-bold text-slate-700"
            >
              {dict.common.refresh}
            </button>
          </div>
        </div>

        <div className="mt-5 overflow-hidden rounded-2xl border border-slate-100">
          {isLoading && videos.length === 0 ? (
            <HistoryEmptyState message={dict.dashboard.loadingVideos} />
          ) : videos.length === 0 ? (
            <HistoryEmptyState message={dict.dashboard.noVideos} />
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-100 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-black uppercase tracking-[0.2em] text-slate-500">
                  <tr>
                    <th className="px-4 py-3">{dict.dashboard.created}</th>
                    <th className="px-4 py-3">{dict.common.status}</th>
                    <th className="px-4 py-3">{dict.dashboard.credits}</th>
                    <th className="px-4 py-3">{dict.dashboard.provider}</th>
                    <th className="px-4 py-3">{dict.common.action}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {videos.map((video) => (
                    <Fragment key={video.id}>
                      <tr>
                        <td className="px-4 py-4 text-slate-600">
                          {new Date(video.created_at).toLocaleString()}
                        </td>
                        <td className="px-4 py-4">
                          <VideoStatus status={video.status} />
                          {video.failure_reason ? (
                            <p className="mt-2 max-w-xs text-xs font-semibold text-red-600">
                              {video.failure_reason}
                            </p>
                          ) : null}
                        </td>
                        <td className="px-4 py-4 font-bold text-slate-700">{video.credits_used}</td>
                        <td className="px-4 py-4 font-mono text-xs text-slate-500">
                          {video.heygen_video_id ?? dict.common.pending}
                        </td>
                        <td className="px-4 py-4">
                          <div className="flex flex-wrap gap-2">
                            <button
                              type="button"
                              disabled={video.status !== "done"}
                              onClick={() => void previewVideo(video.id)}
                              className="rounded-full border border-slate-300 px-4 py-2 text-xs font-bold text-slate-700 disabled:cursor-not-allowed disabled:border-slate-200 disabled:text-slate-400"
                            >
                              {dict.common.preview}
                            </button>
                            <button
                              type="button"
                              disabled={video.status !== "done"}
                              onClick={() => void downloadVideo(video.id)}
                              className="rounded-full bg-slate-950 px-4 py-2 text-xs font-bold text-white disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-500"
                            >
                              {dict.common.download}
                            </button>
                          </div>
                        </td>
                      </tr>
                      {previewUrls[video.id] ? (
                        <tr>
                          <td colSpan={5} className="bg-slate-50 px-4 py-4">
                            <video
                              controls
                              src={previewUrls[video.id]}
                              className="aspect-video w-full max-w-2xl rounded-2xl bg-slate-950"
                            />
                          </td>
                        </tr>
                      ) : null}
                    </Fragment>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {videos.length >= VIDEO_PAGE_SIZE ? (
          <button
            type="button"
            disabled={isLoadingMore}
            onClick={() => void loadMoreVideos()}
            className="mt-5 rounded-full border border-slate-300 px-5 py-3 text-sm font-bold text-slate-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isLoadingMore ? dict.common.loading : dict.dashboard.loadMore}
          </button>
        ) : null}
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white/85 p-6 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">Jobs</p>
        <h2 className="mt-2 text-2xl font-black text-slate-950">{dict.dashboard.pipelineQueue}</h2>

        <div className="mt-5 grid gap-3">
          {isLoading && jobs.length === 0 ? (
            <HistoryEmptyState message={dict.dashboard.loadingJobs} />
          ) : jobs.length === 0 ? (
            <HistoryEmptyState message={dict.dashboard.noJobsYet} />
          ) : (
            jobs.map((job) => (
              <article
                key={job.id}
                className="rounded-2xl border border-slate-100 bg-slate-50/80 p-4"
              >
                <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
                  <div>
                    <div className="flex flex-wrap items-center gap-3">
                      <h3 className="text-lg font-black text-slate-950">{formatJobType(job.type)}</h3>
                      <JobStatus status={job.status} />
                    </div>
                    <p className="mt-2 text-sm text-slate-500">
                      {job.progress_step ?? dict.common.waiting} - {new Date(job.created_at).toLocaleString()}
                    </p>
                    <p className="mt-2 text-sm font-semibold text-slate-600">
                      {dict.dashboard.estimatedWait} {estimatedWait(job)} - {priorityLabel(plan)}
                    </p>
                    <p className="mt-2 font-mono text-xs text-slate-400">{job.id}</p>
                    {job.failure_reason ? (
                      <p className="mt-3 rounded-2xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">
                        {job.failure_reason}
                      </p>
                    ) : null}
                    {jobEvents[job.id] ? (
                      <ol className="mt-4 space-y-2 border-l-2 border-slate-200 pl-4">
                        {jobEvents[job.id].map((event) => (
                          <li key={event.id}>
                            <p className="text-sm font-black text-slate-800">{formatJobType(event.event_type)}</p>
                            <p className="text-xs text-slate-500">
                              {event.message ?? "event"} - {new Date(event.created_at).toLocaleString()}
                            </p>
                          </li>
                        ))}
                      </ol>
                    ) : null}
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => void toggleJobEvents(job.id)}
                      className="rounded-full border border-slate-300 px-5 py-3 text-sm font-bold text-slate-700"
                    >
                      {jobEvents[job.id] ? dict.dashboard.hideEvents : dict.dashboard.timeline}
                    </button>
                    {job.status === "failed" ? (
                      <button
                        type="button"
                        onClick={() => void retryJob(job.id)}
                        className="rounded-full border border-slate-300 px-5 py-3 text-sm font-bold text-slate-700"
                      >
                        {dict.common.retry}
                      </button>
                    ) : null}
                  </div>
                </div>
              </article>
            ))
          )}
        </div>
      </section>
    </main>
  );
}

function HistoryEmptyState({ message }: { message: string }) {
  return (
    <div className="rounded-2xl border border-dashed border-slate-300 bg-white/60 px-4 py-8 text-center text-sm font-semibold text-slate-500">
      {message}
    </div>
  );
}

function VideoStatus({ status }: { status: string }) {
  const tone =
    status === "done"
      ? "bg-teal-50 text-teal-700"
      : status === "failed"
        ? "bg-red-50 text-red-700"
        : "bg-amber-50 text-amber-700";

  return <span className={`rounded-full px-3 py-1 text-xs font-black uppercase ${tone}`}>{status}</span>;
}

function buildVideoHistoryPath(status: string, offset: number) {
  const params = new URLSearchParams({
    limit: String(VIDEO_PAGE_SIZE),
    offset: String(offset),
  });
  if (status !== "all") {
    params.set("status", status);
  }
  return `/api/v1/history/videos?${params.toString()}`;
}

function estimatedWait(job: JobRead) {
  if (job.status === "succeeded" || job.status === "failed") {
    return "complete";
  }
  if (job.type === "video") {
    return "5-15 min";
  }
  if (job.type === "avatar") {
    return "10-30 min";
  }
  return "under 2 min";
}

function priorityLabel(plan: string) {
  return plan === "pro" ? "priority queue" : "standard queue";
}
