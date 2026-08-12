"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ChevronDown, HelpCircle } from "lucide-react";
import { useDictionary } from "@/lib/i18n-client";

export function FAQSection() {
  const [openIndex, setOpenIndex] = useState<number | null>(0);
  const copy = useDictionary();

  return (
    <section id="faq" className="scroll-mt-24 mx-auto max-w-4xl px-6">
      <div className="text-center mb-16">
        <h2 className="text-sm font-black uppercase tracking-[0.3em] text-teal-600">{copy.faq.eyebrow}</h2>
        <p className="mt-4 text-4xl font-black tracking-tight text-slate-950">
          {copy.faq.title}
        </p>
      </div>

      <div className="space-y-4">
        {copy.faq.items.map((faq, idx) => (
          <div 
            key={idx}
            className={`overflow-hidden rounded-3xl border transition-all ${
              openIndex === idx 
                ? "border-teal-200 bg-teal-50/30 shadow-sm" 
                : "border-slate-100 bg-white hover:border-slate-200"
            }`}
          >
            <button
              onClick={() => setOpenIndex(openIndex === idx ? null : idx)}
              className="flex w-full items-center justify-between p-6 text-left"
            >
              <div className="flex items-center gap-4">
                <div className={`flex h-8 w-8 items-center justify-center rounded-xl ${
                  openIndex === idx ? "bg-teal-600 text-white" : "bg-slate-100 text-slate-500"
                }`}>
                  <HelpCircle size={18} />
                </div>
                <span className={`text-lg font-bold ${openIndex === idx ? "text-slate-950" : "text-slate-700"}`}>
                  {faq[0]}
                </span>
              </div>
              <ChevronDown 
                size={20} 
                className={`text-slate-400 transition-transform duration-300 ${openIndex === idx ? "rotate-180" : ""}`} 
              />
            </button>
            
            <AnimatePresence>
              {openIndex === idx && (
                <motion.div
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: "auto", opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: 0.3, ease: "easeInOut" }}
                >
                  <div className="px-6 pb-6 pt-0 ml-12">
                    <p className="text-slate-600 leading-relaxed">
                      {faq[1]}
                    </p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        ))}
      </div>
    </section>
  );
}
