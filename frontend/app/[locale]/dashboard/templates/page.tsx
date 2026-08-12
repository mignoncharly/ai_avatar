"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { useDictionary } from "@/lib/i18n-client";
import { apiFetch, authHeaders } from "@/lib/api";
import { getStoredToken } from "@/lib/auth";
import type { ScriptGenerateResponse, ScriptTemplateRead } from "@/types/api";

const languages = ["English", "Spanish", "French", "German", "Italian", "Portuguese", "Dutch"];

export default function TemplatesPage() {
  const router = useRouter();
  const dict = useDictionary();
  const [templates, setTemplates] = useState<ScriptTemplateRead[]>([]);
  const [name, setName] = useState("");
  const [language, setLanguage] = useState("English");
  const [template, setTemplate] = useState("Hook, three concise points, clear CTA.");
  const [topic, setTopic] = useState("");
  const [generated, setGenerated] = useState("");
  const [error, setError] = useState<string | null>(null);

  const loadTemplates = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }
    try {
      setTemplates(await apiFetch<ScriptTemplateRead[]>("/api/v1/templates", { headers: authHeaders(token) }));
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Unable to load templates.");
    }
  }, [router]);

  useEffect(() => {
    const timeout = window.setTimeout(() => void loadTemplates(), 0);
    return () => window.clearTimeout(timeout);
  }, [loadTemplates]);

  async function saveTemplate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }
    try {
      await apiFetch<ScriptTemplateRead>("/api/v1/templates", {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify({ name, language, template, description: null, is_public: false }),
      });
      setName("");
      await loadTemplates();
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Unable to save template.");
    }
  }

  async function generateScript() {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }
    try {
      const response = await apiFetch<ScriptGenerateResponse>("/api/v1/scripts/generate", {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify({ topic, language, template }),
      });
      setGenerated(response.script);
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Unable to generate script.");
    }
  }

  return (
    <main className="grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
      <section className="rounded-3xl border border-slate-200 bg-white/85 p-8 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">{dict.common.templates}</p>
        <h1 className="mt-3 text-4xl font-black text-slate-950">{dict.dashboard.templatesTitle}</h1>
        {error ? <p className="mt-4 rounded-2xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</p> : null}
        <form onSubmit={saveTemplate} className="mt-6 space-y-4">
          <input value={name} onChange={(event) => setName(event.target.value)} required placeholder={dict.dashboard.templateName} className="w-full rounded-2xl border border-slate-200 px-4 py-3" />
          <select value={language} onChange={(event) => setLanguage(event.target.value)} className="w-full rounded-2xl border border-slate-200 px-4 py-3">
            {languages.map((item) => <option key={item}>{item}</option>)}
          </select>
          <textarea value={template} onChange={(event) => setTemplate(event.target.value)} rows={7} className="w-full rounded-2xl border border-slate-200 px-4 py-3" />
          <button className="rounded-full bg-slate-950 px-5 py-3 text-sm font-bold text-white">{dict.dashboard.saveTemplate}</button>
        </form>
      </section>
      <section className="space-y-5">
        <section className="rounded-3xl border border-slate-200 bg-white/85 p-6 shadow-sm">
          <h2 className="text-2xl font-black text-slate-950">{dict.dashboard.generateWithTemplate}</h2>
          <textarea value={topic} onChange={(event) => setTopic(event.target.value)} rows={4} placeholder="Topic" className="mt-4 w-full rounded-2xl border border-slate-200 px-4 py-3" />
          <button type="button" onClick={() => void generateScript()} className="mt-4 rounded-full bg-teal-700 px-5 py-3 text-sm font-bold text-white">Generate script</button>
          {generated ? <pre className="mt-4 whitespace-pre-wrap rounded-2xl bg-slate-950 p-4 text-sm text-white">{generated}</pre> : null}
        </section>
        <section className="rounded-3xl border border-slate-200 bg-white/85 p-6 shadow-sm">
          <h2 className="text-2xl font-black text-slate-950">{dict.dashboard.savedTemplates}</h2>
          <div className="mt-4 space-y-3">
            {templates.map((item) => (
              <button key={item.id} type="button" onClick={() => { setTemplate(item.template); setLanguage(item.language ?? "English"); }} className="w-full rounded-2xl border border-slate-100 bg-slate-50 p-4 text-left">
                <p className="font-black text-slate-950">{item.name}</p>
                <p className="text-sm text-slate-500">{item.language ?? "Any language"}</p>
              </button>
            ))}
          </div>
        </section>
      </section>
    </main>
  );
}
