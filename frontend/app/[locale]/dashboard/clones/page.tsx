"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { useDictionary } from "@/lib/i18n-client";
import { ApiError, apiFetch, authHeaders } from "@/lib/api";
import { clearAuthSession, getStoredToken } from "@/lib/auth";
import type { AvatarQueuedResponse, AvatarRead } from "@/types/api";

export default function ClonesPage() {
  const router = useRouter();
  const dict = useDictionary();
  const [avatars, setAvatars] = useState<AvatarRead[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const loadAvatars = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }

    try {
      setIsLoading(true);
      const avatarList = await apiFetch<AvatarRead[]>("/api/v1/avatars", {
        headers: authHeaders(token),
      });
      setAvatars(avatarList);
      setError(null);
    } catch (caughtError) {
      if (caughtError instanceof ApiError && caughtError.status === 401) {
        clearAuthSession();
        router.push("/login");
        return;
      }
      setError(caughtError instanceof Error ? caughtError.message : "Unable to load clones.");
    } finally {
      setIsLoading(false);
    }
  }, [router]);

  async function retryAvatar(avatarId: string) {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }

    try {
      const result = await apiFetch<AvatarQueuedResponse>(`/api/v1/avatars/${avatarId}/retry`, {
        method: "POST",
        headers: authHeaders(token),
      });
      setAvatars((current) =>
        current.map((avatar) => (avatar.id === avatarId ? result.avatar : avatar)),
      );
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Retry failed.");
    }
  }

  useEffect(() => {
    const initialLoad = window.setTimeout(() => void loadAvatars(), 0);
    const interval = window.setInterval(() => void loadAvatars(), 10000);
    return () => {
      window.clearTimeout(initialLoad);
      window.clearInterval(interval);
    };
  }, [loadAvatars]);

  return (
    <main className="space-y-6">
      <section className="rounded-3xl border border-slate-200 bg-white/80 p-8 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">{dict.common.myClones}</p>
        <h1 className="mt-3 text-4xl font-black text-slate-950">{dict.dashboard.manageClones}</h1>
        <p className="mt-3 text-slate-600">
          {dict.dashboard.manageClonesDesc}
        </p>
      </section>

      {error ? (
        <section className="rounded-3xl border border-red-100 bg-red-50 p-5 font-semibold text-red-700">
          {error}
        </section>
      ) : null}

      <section className="grid gap-4">
        {isLoading && avatars.length === 0 ? (
          <CloneEmptyState message={dict.dashboard.loadingClones} dict={dict} />
        ) : avatars.length === 0 ? (
          <CloneEmptyState message={dict.dashboard.noClones} dict={dict} />
        ) : (
          avatars.map((avatar) => (
            <article
              key={avatar.id}
              className="rounded-3xl border border-slate-200 bg-white/85 p-6 shadow-sm"
            >
              <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
                <div>
                  <div className="flex flex-wrap items-center gap-3">
                    <h2 className="text-2xl font-black text-slate-950">{avatar.name}</h2>
                    <StatusBadge status={avatar.status} />
                  </div>
                  <p className="mt-2 text-sm text-slate-500">
                    {dict.dashboard.created} {new Date(avatar.created_at).toLocaleString()}
                  </p>
                  <dl className="mt-4 grid gap-2 text-sm text-slate-600 md:grid-cols-2">
                    <div>
                      <dt className="font-bold">{dict.dashboard.elevenlabsVoice}</dt>
                      <dd className="font-mono text-xs">{avatar.elevenlabs_voice_id ?? dict.common.pending}</dd>
                    </div>
                    <div>
                      <dt className="font-bold">{dict.dashboard.heygenAvatar}</dt>
                      <dd className="font-mono text-xs">{avatar.heygen_avatar_id ?? dict.common.pending}</dd>
                    </div>
                  </dl>
                  {avatar.failure_reason ? (
                    <p className="mt-4 rounded-2xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">
                      {avatar.failure_reason}
                    </p>
                  ) : null}
                </div>
                <div className="flex gap-3">
                  {avatar.status === "ready" ? (
                    <Link
                      href="/dashboard/generate"
                      className="rounded-full bg-slate-950 px-5 py-3 text-sm font-bold text-white"
                    >
                      Use
                    </Link>
                  ) : null}
                  {avatar.status === "failed" ? (
                    <button
                      type="button"
                      onClick={() => void retryAvatar(avatar.id)}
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
      </section>
    </main>
  );
}

function CloneEmptyState({ message, dict }: { message: string; dict: any }) {
  return (
    <section className="rounded-3xl border border-dashed border-slate-300 bg-white/60 p-8 text-center">
      <p className="font-semibold text-slate-600">{message}</p>
      <Link href="/dashboard/create-clone" className="mt-4 inline-flex font-bold text-teal-700">
        {dict.dashboard.createClone}
      </Link>
    </section>
  );
}

function StatusBadge({ status }: { status: string }) {
  const tone =
    status === "ready"
      ? "bg-teal-50 text-teal-700"
      : status === "failed"
        ? "bg-red-50 text-red-700"
        : "bg-amber-50 text-amber-700";

  return <span className={`rounded-full px-3 py-1 text-xs font-black uppercase ${tone}`}>{status}</span>;
}
