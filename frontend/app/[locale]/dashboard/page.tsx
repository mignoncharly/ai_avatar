"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import { DashboardCard } from "@/components/dashboard/DashboardCard";
import { RecentJobs } from "@/components/jobs/RecentJobs";
import { ApiError, apiFetch, authHeaders } from "@/lib/api";
import { clearAuthSession, getStoredToken } from "@/lib/auth";
import { useDictionary } from "@/lib/i18n-client";
import { localeFromPathname, withLocale } from "@/lib/routing";
import type { DashboardSummary } from "@/types/api";

export default function DashboardPage() {
  const router = useRouter();
  const pathname = usePathname();
  const locale = localeFromPathname(pathname);
  const copy = useDictionary();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      router.push(withLocale("/login", locale));
      return;
    }
    const accessToken = token;

    async function loadSummary() {
      try {
        const dashboardSummary = await apiFetch<DashboardSummary>("/api/v1/dashboard/summary", {
          headers: authHeaders(accessToken),
        });
        setSummary(dashboardSummary);
      } catch (caughtError) {
        if (caughtError instanceof ApiError && caughtError.status === 401) {
          clearAuthSession();
          router.push(withLocale("/login", locale));
          return;
        }

        setError(caughtError instanceof Error ? caughtError.message : copy.dashboard.loadError);
      }
    }

    const timeout = window.setTimeout(() => void loadSummary(), 0);
    return () => window.clearTimeout(timeout);
  }, [copy.dashboard.loadError, locale, router]);

  const summaryCards = [
    { label: copy.dashboard.plan, value: summary?.plan ?? copy.common.loading },
    { label: copy.dashboard.credits, value: String(summary?.credits_balance ?? 0) },
    { label: copy.dashboard.avatars, value: String(summary?.avatar_count ?? 0) },
    { label: copy.dashboard.videos, value: String(summary?.video_count ?? 0) },
  ];

  return (
    <main className="space-y-8">
      <section>
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">
          {copy.dashboard.eyebrow}
        </p>
        <h1 className="mt-3 max-w-3xl text-4xl font-black tracking-tight text-slate-950 md:text-6xl">
          {copy.dashboard.title}
        </h1>
      </section>

      {error ? (
        <section className="rounded-3xl border border-red-100 bg-red-50 p-5 font-semibold text-red-700">
          {error}
        </section>
      ) : null}

      <section className="grid gap-4 md:grid-cols-4">
        {summaryCards.map((card) => (
          <DashboardCard key={card.label} label={card.label} value={card.value} />
        ))}
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white/80 p-6 shadow-sm">
        <h2 className="text-xl font-bold text-slate-950">{copy.dashboard.activeTitle}</h2>
        <p className="mt-2 max-w-2xl text-slate-600">
          {copy.dashboard.activeText}
        </p>
        <div className="mt-5 flex flex-wrap gap-3">
          <Link className="rounded-full bg-slate-950 px-5 py-3 text-sm font-bold text-white" href={withLocale("/dashboard/create-clone", locale)}>
            {copy.dashboard.createClone}
          </Link>
          <Link className="rounded-full border border-slate-300 px-5 py-3 text-sm font-bold text-slate-700" href={withLocale("/dashboard/generate", locale)}>
            {copy.dashboard.generateVideo}
          </Link>
          <Link className="rounded-full border border-slate-300 px-5 py-3 text-sm font-bold text-slate-700" href={withLocale("/dashboard/history", locale)}>
            {copy.dashboard.viewHistory}
          </Link>
        </div>
      </section>

      <RecentJobs jobs={summary?.recent_jobs ?? []} />
    </main>
  );
}
