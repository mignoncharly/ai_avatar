"use client";

import { CheckCircle2, AlertCircle } from "lucide-react";
import { useDictionary } from "@/lib/i18n-client";

export function DatasetQualityGuidance() {
  const copy = useDictionary();

  return (
    <section className="rounded-[2rem] border border-slate-200 bg-white/50 backdrop-blur-sm p-8 shadow-sm">
      <h2 className="text-xl font-black text-slate-950 flex items-center gap-2">
        <AlertCircle className="text-teal-600" size={20} />
        {copy.avatar.qualityTitle}
      </h2>
      <p className="mt-2 text-sm text-slate-500 font-medium">
        {copy.avatar.qualityIntro}
      </p>
      
      <ul className="mt-6 space-y-4">
        {copy.avatar.guidelines.map((item, idx) => (
          <li key={idx} className="flex items-start gap-3">
            <div className="mt-1 flex-shrink-0">
              <CheckCircle2 className="text-teal-500" size={16} />
            </div>
            <span className="text-sm font-semibold text-slate-600 leading-relaxed">
              {item}
            </span>
          </li>
        ))}
      </ul>

      <div className="mt-8 rounded-2xl bg-slate-900 p-4 text-white">
        <p className="text-xs font-black uppercase tracking-widest text-slate-400">{copy.avatar.proTip}</p>
        <p className="mt-1 text-sm font-bold">
          {copy.avatar.proTipText}
        </p>
      </div>
    </section>
  );
}
