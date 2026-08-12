import type { RecentJob } from "@/types/api";
import { useDictionary } from "@/lib/i18n-client";

type RecentJobsProps = {
  jobs: RecentJob[];
};

export function RecentJobs({ jobs }: RecentJobsProps) {
  const copy = useDictionary();
  return (
    <section className="rounded-3xl border border-slate-200 bg-white/85 p-6 shadow-sm">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">
            {copy.dashboard.jobQueue}
          </p>
          <h2 className="mt-2 text-2xl font-black text-slate-950">{copy.dashboard.recentJobs}</h2>
        </div>
      </div>

      <div className="mt-5 space-y-3">
        {jobs.length === 0 ? (
          <p className="rounded-2xl border border-dashed border-slate-300 bg-white/60 px-4 py-5 text-sm font-semibold text-slate-500">
            {copy.dashboard.noJobs}
          </p>
        ) : (
          jobs.map((job) => (
            <article
              key={job.id}
              className="flex flex-col gap-3 rounded-2xl border border-slate-100 bg-slate-50/80 px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
            >
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <p className="font-black text-slate-950">{formatJobType(job.type)}</p>
                  <JobStatus status={job.status} />
                </div>
                <p className="mt-1 text-sm text-slate-500">
                  {job.progress_step ?? copy.dashboard.waiting} · {new Date(job.created_at).toLocaleString()}
                </p>
              </div>
              <p className="font-mono text-xs text-slate-400">{job.id.slice(0, 8)}</p>
            </article>
          ))
        )}
      </div>
    </section>
  );
}

export function JobStatus({ status }: { status: string }) {
  const tone =
    status === "done" || status === "succeeded"
      ? "bg-teal-50 text-teal-700"
      : status === "failed"
        ? "bg-red-50 text-red-700"
        : status === "processing" || status === "queued" || status === "running"
          ? "bg-amber-50 text-amber-700"
          : "bg-slate-100 text-slate-600";

  return <span className={`rounded-full px-3 py-1 text-xs font-black uppercase ${tone}`}>{status}</span>;
}

export function formatJobType(type: string) {
  return type
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}
