"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { useDictionary } from "@/lib/i18n-client";
import { apiFetch, authHeaders } from "@/lib/api";
import { getStoredToken } from "@/lib/auth";
import { clearAuthForUnauthorized, userFacingError } from "@/lib/errors";
import type { SecuritySession } from "@/types/api";

export default function SettingsPage() {
  const router = useRouter();
  const dict = useDictionary();
  const [session, setSession] = useState<SecuritySession | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const loadSession = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }

    try {
      setIsLoading(true);
      const securitySession = await apiFetch<SecuritySession>("/api/v1/security/session", {
        headers: authHeaders(token),
      });
      setSession(securitySession);
      setError(null);
    } catch (caughtError) {
      if (clearAuthForUnauthorized(caughtError)) {
        router.push("/login");
        return;
      }
      setError(userFacingError(caughtError));
    } finally {
      setIsLoading(false);
    }
  }, [router]);

  useEffect(() => {
    const timeout = window.setTimeout(() => void loadSession(), 0);
    return () => window.clearTimeout(timeout);
  }, [loadSession]);

  return (
    <main className="space-y-6">
      <section className="rounded-3xl border border-slate-200 bg-white/80 p-8 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">{dict.nav.settings}</p>
        <h1 className="mt-3 text-4xl font-black text-slate-950">{dict.dashboard.settingsTitle}</h1>
        <p className="mt-3 max-w-2xl text-slate-600">
          {dict.dashboard.settingsDesc}
        </p>
      </section>

      {error ? (
        <section className="rounded-3xl border border-red-100 bg-red-50 p-5 font-semibold text-red-700">
          {error}
        </section>
      ) : null}

      <section className="grid gap-4 md:grid-cols-2">
        <SecurityCard label="Email" value={session?.email ?? (isLoading ? dict.common.loading : "Unavailable")} />
        <SecurityCard label="Auth mode" value={session?.auth_mode ?? "bearer_token"} />
        <SecurityCard label="Plan" value={session?.plan ?? dict.common.loading} />
        <SecurityCard label="Subscription" value={session?.subscription_status ?? dict.common.loading} />
        <SecurityCard label="Rate limit" value={`${session?.rate_limit_rps ?? 0} req/sec`} />
        <SecurityCard label="Secure transport" value={session?.secure_transport ? "HTTPS" : "Local HTTP"} />
        <SecurityCard label="Request ID" value={session?.request_id ?? dict.common.pending} mono />
        <SecurityCard label="User ID" value={session?.user_id ?? dict.common.pending} mono />
      </section>

      <section className="rounded-3xl border border-amber-100 bg-amber-50 p-5 text-sm font-semibold text-amber-800">
        {dict.dashboard.settingsNote}
      </section>
    </main>
  );
}

function SecurityCard({ label, value, mono = false }: { label: string; value: string; mono?: boolean }) {
  return (
    <article className="rounded-3xl border border-slate-200 bg-white/85 p-6 shadow-sm">
      <p className="text-sm font-semibold uppercase tracking-[0.2em] text-slate-500">{label}</p>
      <p className={`mt-3 break-all text-xl font-black text-slate-950 ${mono ? "font-mono text-sm" : ""}`}>
        {value}
      </p>
    </article>
  );
}
