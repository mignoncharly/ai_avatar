"use client";

import { useDictionary } from "@/lib/i18n-client";

import { motion } from "framer-motion";
import { Shield, Scale, FileText, Lock } from "lucide-react";

export default function TermsPage() {
  const dict = useDictionary();
  const sections = [
    {
      title: dict.legal.termsSections[0].title,
      content: dict.legal.termsSections[0].content,
      icon: Shield
    },
    {
      title: dict.legal.termsSections[1].title,
      content: dict.legal.termsSections[1].content,
      icon: Scale
    },
    {
      title: dict.legal.termsSections[2].title,
      content: dict.legal.termsSections[2].content,
      icon: FileText
    },
    {
      title: dict.legal.termsSections[3].title,
      content: dict.legal.termsSections[3].content,
      icon: Lock
    }
  ];

  return (
    <div className="flex flex-col gap-16 pb-24">
      <section className="text-center">
        <h1 className="text-4xl font-black tracking-tight text-slate-950 md:text-6xl">
          {dict.legal.termsTitle.split(" ")[0]} <span className="text-teal-600">{dict.legal.termsTitle.split(" ").slice(1).join(" ")}</span>
        </h1>
        <p className="mt-6 mx-auto max-w-2xl text-lg text-slate-600">
          {dict.legal.termsUpdated}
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

      <section className="mx-auto max-w-2xl rounded-3xl bg-slate-950 p-8 text-white text-center">
        <h3 className="text-xl font-bold">{dict.legal.termsQuestions}</h3>
        <p className="mt-2 text-slate-400">{dict.legal.termsQuestionsDesc}</p>
        <button className="mt-6 rounded-full bg-teal-600 px-8 py-3 font-bold text-white transition-transform hover:scale-105">
          {dict.legal.contactLegal}
        </button>
      </section>
    </div>
  );
}
