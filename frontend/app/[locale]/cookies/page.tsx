"use client";

import { useDictionary } from "@/lib/i18n-client";

import { motion } from "framer-motion";
import { Cookie, ShieldCheck, Settings, Eye } from "lucide-react";

export default function CookiePolicyPage() {
  const dict = useDictionary();
  const sections = [
    {
      title: dict.legal.cookiesSections[0].title,
      content: dict.legal.cookiesSections[0].content,
      icon: Cookie
    },
    {
      title: dict.legal.cookiesSections[1].title,
      content: dict.legal.cookiesSections[1].content,
      icon: Eye
    },
    {
      title: dict.legal.cookiesSections[2].title,
      content: dict.legal.cookiesSections[2].content,
      icon: Settings
    },
    {
      title: dict.legal.cookiesSections[3].title,
      content: dict.legal.cookiesSections[3].content,
      icon: ShieldCheck
    }
  ];

  return (
    <div className="flex flex-col gap-16 pb-24">
      <section className="text-center">
        <h1 className="text-4xl font-black tracking-tight text-slate-950 md:text-6xl">
          {dict.legal.cookiesTitle.split(" ")[0]} <span className="text-teal-600">{dict.legal.cookiesTitle.split(" ").slice(1).join(" ")}</span>
        </h1>
        <p className="mt-6 mx-auto max-w-2xl text-lg text-slate-600">
          {dict.legal.cookiesUpdated}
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
        <h3 className="text-xl font-bold">{dict.legal.cookieQuestions}</h3>
        <p className="mt-2 text-slate-400">{dict.legal.cookieQuestionsDesc}</p>
        <button className="mt-6 rounded-full bg-teal-600 px-8 py-3 font-bold text-white transition-transform hover:scale-105">
          {dict.legal.contactPrivacy}
        </button>
      </section>
    </div>
  );
}
