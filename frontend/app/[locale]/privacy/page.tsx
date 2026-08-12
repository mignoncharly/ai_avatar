"use client";

import { useDictionary } from "@/lib/i18n-client";

import { motion } from "framer-motion";
import { Eye, ShieldCheck, Database, Trash2 } from "lucide-react";

export default function PrivacyPage() {
  const dict = useDictionary();
  const sections = [
    {
      title: dict.legal.privacySections[0].title,
      content: dict.legal.privacySections[0].content,
      icon: Eye
    },
    {
      title: dict.legal.privacySections[1].title,
      content: dict.legal.privacySections[1].content,
      icon: Database
    },
    {
      title: dict.legal.privacySections[2].title,
      content: dict.legal.privacySections[2].content,
      icon: ShieldCheck
    },
    {
      title: dict.legal.privacySections[3].title,
      content: dict.legal.privacySections[3].content,
      icon: Trash2
    }
  ];

  return (
    <div className="flex flex-col gap-16 pb-24">
      <section className="text-center">
        <h1 className="text-4xl font-black tracking-tight text-slate-950 md:text-6xl">
          {dict.legal.privacyTitle.split(" ")[0]} <span className="text-teal-600">{dict.legal.privacyTitle.split(" ").slice(1).join(" ")}</span>
        </h1>
        <p className="mt-6 mx-auto max-w-2xl text-lg text-slate-600">
          {dict.legal.privacyUpdated}
        </p>
      </section>

      <div className="mx-auto max-w-4xl space-y-12">
        {sections.map((section, idx) => (
          <motion.div 
            key={idx}
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="rounded-[2.5rem] border border-slate-100 bg-white p-8 shadow-sm md:p-12"
          >
            <div className="mb-6 flex h-12 w-12 items-center justify-center rounded-2xl bg-teal-50 text-teal-600">
              <section.icon size={24} />
            </div>
            <h2 className="text-2xl font-black text-slate-950">{section.title}</h2>
            <div className="mt-6 text-lg leading-relaxed text-slate-600 space-y-4">
              <p>{section.content}</p>
            </div>
          </motion.div>
        ))}
      </div>

      <section className="mx-auto max-w-2xl rounded-3xl bg-slate-50 p-8 text-center border border-slate-100">
        <h3 className="text-xl font-bold text-slate-900">{dict.legal.dedicatedPrivacy}</h3>
        <p className="mt-2 text-slate-500">{dict.legal.dedicatedPrivacyDesc}</p>
        <button className="mt-6 rounded-full bg-slate-900 px-8 py-3 font-bold text-white transition-transform hover:scale-105">
          {dict.legal.downloadData}
        </button>
      </section>
    </div>
  );
}
