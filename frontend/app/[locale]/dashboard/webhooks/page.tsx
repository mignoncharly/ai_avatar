"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { useDictionary } from "@/lib/i18n-client";
import { apiFetch, authHeaders } from "@/lib/api";
import { getStoredToken } from "@/lib/auth";
import type { ApiKeyCreateResponse, ApiKeyRead, WebhookCreateResponse, WebhookRead } from "@/types/api";

export default function WebhooksPage() {
  const router = useRouter();
  const dict = useDictionary();
  const [webhooks, setWebhooks] = useState<WebhookRead[]>([]);
  const [apiKeys, setApiKeys] = useState<ApiKeyRead[]>([]);
  const [targetUrl, setTargetUrl] = useState("");
  const [keyName, setKeyName] = useState("");
  const [secret, setSecret] = useState("");
  const [apiToken, setApiToken] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }
    const [hookList, keyList] = await Promise.all([
      apiFetch<WebhookRead[]>("/api/v1/webhooks", { headers: authHeaders(token) }),
      apiFetch<ApiKeyRead[]>("/api/v1/api-keys", { headers: authHeaders(token) }),
    ]);
    setWebhooks(hookList);
    setApiKeys(keyList);
  }, [router]);

  useEffect(() => {
    const timeout = window.setTimeout(() => void load(), 0);
    return () => window.clearTimeout(timeout);
  }, [load]);

  async function createWebhook(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const token = getStoredToken();
    if (!token) return;
    try {
      const response = await apiFetch<WebhookCreateResponse>("/api/v1/webhooks", {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify({ target_url: targetUrl, events: ["video.completed"] }),
      });
      setSecret(response.signing_secret);
      setTargetUrl("");
      await load();
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Unable to create webhook.");
    }
  }

  async function rotateWebhook(webhookId: string) {
    const token = getStoredToken();
    if (!token) return;
    try {
      const response = await apiFetch<WebhookCreateResponse>(`/api/v1/webhooks/${webhookId}/rotate`, {
        method: "POST",
        headers: authHeaders(token),
      });
      setSecret(response.signing_secret);
      await load();
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Unable to rotate webhook secret.");
    }
  }

  async function createApiKey(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const token = getStoredToken();
    if (!token) return;
    try {
      const response = await apiFetch<ApiKeyCreateResponse>("/api/v1/api-keys", {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify({ name: keyName }),
      });
      setApiToken(response.token);
      setKeyName("");
      await load();
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Unable to create API key.");
    }
  }

  return (
    <main className="grid gap-6 lg:grid-cols-2">
      <section className="rounded-3xl border border-slate-200 bg-white/85 p-8 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">{dict.nav.webhooks}</p>
        <h1 className="mt-3 text-4xl font-black text-slate-950">{dict.dashboard.webhooksTitle}</h1>
        {error ? <p className="mt-4 rounded-2xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</p> : null}
        <form onSubmit={createWebhook} className="mt-6 space-y-3">
          <input value={targetUrl} onChange={(event) => setTargetUrl(event.target.value)} required placeholder="https://example.com/webhook" className="w-full rounded-2xl border border-slate-200 px-4 py-3" />
          <button className="rounded-full bg-slate-950 px-5 py-3 text-sm font-bold text-white">{dict.dashboard.createWebhook}</button>
        </form>
        {secret ? <p className="mt-4 break-all rounded-2xl bg-amber-50 p-4 text-sm font-semibold text-amber-800">{dict.dashboard.saveSecret} {secret}</p> : null}
        <div className="mt-5 space-y-3">
          {webhooks.map((hook) => (
            <div key={hook.id} className="rounded-2xl bg-slate-50 p-4 text-sm">
              <p className="break-all font-semibold text-slate-900">{hook.target_url}</p>
              <p className="mt-2 text-slate-600">{hook.events.join(", ")}</p>
              <p className="mt-2 break-all text-xs text-slate-500">Fingerprint: {hook.secret_fingerprint}</p>
              {hook.previous_secret_expires_at ? (
                <p className="mt-2 text-xs text-amber-700">Previous secret active until {new Date(hook.previous_secret_expires_at).toLocaleString()}</p>
              ) : null}
              <button type="button" onClick={() => void rotateWebhook(hook.id)} className="mt-3 rounded-full border border-slate-300 px-4 py-2 text-xs font-bold text-slate-800">
                {dict.dashboard.rotateSecret}
              </button>
            </div>
          ))}
        </div>
      </section>
      <section className="rounded-3xl border border-slate-200 bg-white/85 p-8 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">API Access</p>
        <h2 className="mt-3 text-3xl font-black text-slate-950">{dict.dashboard.apiAccessTitle}</h2>
        <form onSubmit={createApiKey} className="mt-6 space-y-3">
          <input value={keyName} onChange={(event) => setKeyName(event.target.value)} required placeholder="Integration key name" className="w-full rounded-2xl border border-slate-200 px-4 py-3" />
          <button className="rounded-full bg-teal-700 px-5 py-3 text-sm font-bold text-white">{dict.dashboard.createApiKey}</button>
        </form>
        {apiToken ? <p className="mt-4 break-all rounded-2xl bg-amber-50 p-4 text-sm font-semibold text-amber-800">{dict.dashboard.saveApiToken} {apiToken}</p> : null}
        <div className="mt-5 space-y-3">
          {apiKeys.map((key) => (
            <div key={key.id} className="rounded-2xl bg-slate-50 p-4 text-sm">
              <p className="font-semibold text-slate-900">{key.name}</p>
              <p className="mt-2 break-all text-xs text-slate-500">Prefix: {key.prefix}</p>
              <p className="mt-1 break-all text-xs text-slate-500">Fingerprint: {key.fingerprint}</p>
              <p className="mt-1 text-xs text-slate-500">Last used: {key.last_used_at ? new Date(key.last_used_at).toLocaleString() : "Never"}</p>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
