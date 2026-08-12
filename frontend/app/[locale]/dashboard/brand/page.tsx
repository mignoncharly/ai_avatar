"use client";

import { FormEvent, useEffect, useState } from "react";
import { useDictionary } from "@/lib/i18n-client";

const STORAGE_KEY = "ai_avatar_pipeline_brand_settings";

type BrandSettings = {
  brandName: string;
  primaryColor: string;
  logoUrl: string;
};

export default function BrandPage() {
  const dict = useDictionary();
  const [settings, setSettings] = useState<BrandSettings>({
    brandName: "",
    primaryColor: "#0f766e",
    logoUrl: "",
  });

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) {
        setSettings(JSON.parse(raw) as BrandSettings);
      }
    }, 0);
    return () => window.clearTimeout(timeout);
  }, []);

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
  }

  return (
    <main className="grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
      <section className="rounded-3xl border border-slate-200 bg-white/85 p-8 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">{dict.nav.brand}</p>
        <h1 className="mt-3 text-4xl font-black text-slate-950">{dict.dashboard.brandTitle}</h1>
        <p className="mt-3 text-slate-600">
          {dict.dashboard.brandDesc}
        </p>
        <form onSubmit={save} className="mt-6 space-y-4">
          <input value={settings.brandName} onChange={(event) => setSettings((current) => ({ ...current, brandName: event.target.value }))} placeholder={dict.dashboard.brandName} className="w-full rounded-2xl border border-slate-200 px-4 py-3" />
          <input value={settings.logoUrl} onChange={(event) => setSettings((current) => ({ ...current, logoUrl: event.target.value }))} placeholder={dict.dashboard.logoUrl} className="w-full rounded-2xl border border-slate-200 px-4 py-3" />
          <input value={settings.primaryColor} onChange={(event) => setSettings((current) => ({ ...current, primaryColor: event.target.value }))} type="color" className="h-14 w-full rounded-2xl border border-slate-200 px-4 py-3" />
          <button className="rounded-full bg-slate-950 px-5 py-3 text-sm font-bold text-white">{dict.dashboard.saveBrand}</button>
        </form>
      </section>
      <section className="rounded-3xl border border-slate-200 bg-white/85 p-8 shadow-sm">
        <div className="rounded-[2rem] p-8 text-white" style={{ backgroundColor: settings.primaryColor }}>
          <p className="text-sm font-semibold uppercase tracking-[0.3em] opacity-80">{dict.dashboard.brandPreview}</p>
          <h2 className="mt-3 text-4xl font-black">{settings.brandName || "Your Brand"}</h2>
          <p className="mt-3 max-w-xl opacity-90">
            {dict.dashboard.brandPreviewDesc}
          </p>
          {settings.logoUrl ? (
            <p className="mt-6 break-all rounded-2xl bg-white/90 p-3 text-sm font-bold text-slate-950">
              Logo: {settings.logoUrl}
            </p>
          ) : null}
        </div>
      </section>
    </main>
  );
}
