"use client";

import Link from "next/link";
import Image from "next/image";
import { motion } from "framer-motion";
import { 
  ArrowRight, 
  Video, 
  Mic, 
  Zap, 
  Shield, 
  BarChart3, 
  Users,
  PlayCircle,
  Sparkles
} from "lucide-react";
import { PricingSection } from "@/components/landing/PricingSection";
import { FAQSection } from "@/components/landing/FAQSection";
import { useDictionary } from "@/lib/i18n-client";
import { localeFromPathname, withLocale } from "@/lib/routing";
import { usePathname } from "next/navigation";

export default function HomePage() {
  const pathname = usePathname();
  const locale = localeFromPathname(pathname);
  const copy = useDictionary();
  
  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1
      }
    }
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: { opacity: 1, y: 0 }
  };

  return (
    <div className="flex flex-col gap-24 pb-24">
      {/* Hero Section */}
      <section className="relative overflow-hidden rounded-[3rem] border border-slate-200 bg-white/50 p-8 shadow-xl shadow-slate-200/50 md:p-20">
        <div className="relative z-10 grid gap-12 lg:grid-cols-2 lg:items-center">
          <motion.div 
            initial="hidden"
            animate="visible"
            variants={containerVariants}
            className="flex flex-col items-start"
          >
            <motion.div 
              variants={itemVariants}
              className="mb-6 flex items-center gap-2 rounded-full bg-teal-50 px-4 py-1.5 text-sm font-bold text-teal-700 ring-1 ring-teal-100"
            >
              <Sparkles size={16} />
              <span>{copy.home.badge}</span>
            </motion.div>
            
            <motion.h1 
              variants={itemVariants}
              className="text-5xl font-black tracking-tight text-slate-950 md:text-7xl"
            >
              {copy.home.titlePrefix} <br />
              <span className="text-teal-600">{copy.home.titleAccent}</span>
            </motion.h1>
            
            <motion.p 
              variants={itemVariants}
              className="mt-8 text-xl leading-8 text-slate-600"
            >
              {copy.home.intro}
            </motion.p>
            
            <motion.div 
              variants={itemVariants}
              className="mt-10 flex flex-wrap gap-4"
            >
              <Link
                href={withLocale("/onboarding", locale)}
                className="flex items-center gap-2 rounded-full bg-slate-950 px-8 py-4 text-base font-bold text-white shadow-lg shadow-slate-200 transition-transform hover:scale-105 active:scale-95"
              >
                {copy.home.startOnboarding} <ArrowRight size={20} />
              </Link>
              <Link
                href={withLocale("/dashboard", locale)}
                className="flex items-center gap-2 rounded-full border border-slate-200 bg-white px-8 py-4 text-base font-bold text-slate-700 transition-colors hover:bg-slate-50"
              >
                {copy.home.goDashboard}
              </Link>
            </motion.div>
          </motion.div>

          <motion.div 
            initial={{ opacity: 0, scale: 0.9, rotate: 2 }}
            animate={{ opacity: 1, scale: 1, rotate: 0 }}
            transition={{ duration: 0.8, delay: 0.2 }}
            className="relative hidden lg:block"
          >
            <div className="absolute -inset-4 rounded-[3rem] bg-gradient-to-tr from-teal-100 to-slate-200 blur-2xl opacity-50" />
            <Image 
              src="/hero.png" 
              alt={copy.home.heroAlt} 
              width={600}
              height={400}
              className="relative rounded-[2.5rem] border border-white shadow-2xl transition-transform duration-700 hover:scale-[1.02]"
              priority
            />
          </motion.div>
        </div>
      </section>

      {/* Onboarding Quick Start Banner */}
      <section className="mx-auto max-w-7xl px-6">
        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="flex flex-col items-center justify-between gap-6 rounded-[2.5rem] bg-teal-600 p-8 text-white shadow-xl shadow-teal-100 md:flex-row md:px-12 md:py-10"
        >
          <div className="flex flex-col gap-2">
            <div className="flex items-center gap-2 text-sm font-black uppercase tracking-widest text-teal-100">
              <Sparkles size={16} />
              <span>{copy.home.limited}</span>
            </div>
            <h3 className="text-3xl font-black tracking-tight md:text-4xl">
              {copy.home.quickTitle}
            </h3>
            <p className="max-w-xl text-lg font-medium text-teal-50">
              {copy.home.quickText}
            </p>
          </div>
          <Link
            href={withLocale("/onboarding", locale)}
            className="flex h-16 w-full items-center justify-center gap-3 rounded-full bg-white px-10 text-lg font-bold text-teal-950 transition-transform hover:scale-105 active:scale-95 md:w-auto"
          >
            {copy.home.launch} <ArrowRight size={20} />
          </Link>
        </motion.div>
      </section>

      {/* How it Works */}
      <section id="how-it-works" className="scroll-mt-24 mx-auto max-w-6xl px-6">
        <div className="text-center">
          <h2 className="text-sm font-black uppercase tracking-[0.3em] text-teal-600">{copy.home.processEyebrow}</h2>
          <p className="mt-4 text-4xl font-black tracking-tight text-slate-950">{copy.home.processTitle}</p>
        </div>

        <div className="mt-16 grid gap-8 md:grid-cols-3">
          {[
            { 
              step: "01", 
              title: copy.steps[0][0], 
              desc: copy.steps[0][1],
              icon: Users,
              color: "bg-blue-500"
            },
            { 
              step: "02", 
              title: copy.steps[1][0], 
              desc: copy.steps[1][1],
              icon: Mic,
              color: "bg-teal-500"
            },
            { 
              step: "03", 
              title: copy.steps[2][0], 
              desc: copy.steps[2][1],
              icon: Video,
              color: "bg-slate-950"
            }
          ].map((item, idx) => (
            <motion.div 
              key={idx}
              whileHover={{ y: -5 }}
              className="relative rounded-3xl border border-slate-100 bg-white p-8 shadow-sm transition-shadow hover:shadow-md"
            >
              <div className={`mb-6 flex h-12 w-12 items-center justify-center rounded-2xl ${item.color} text-white`}>
                <item.icon size={24} />
              </div>
              <span className="text-xs font-black text-slate-300">{item.step}</span>
              <h3 className="mt-2 text-xl font-black text-slate-900">{item.title}</h3>
              <p className="mt-3 text-slate-600">{item.desc}</p>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Features Grid */}
      <section className="mx-auto max-w-7xl px-6">
        <div className="rounded-[3rem] bg-slate-950 p-8 text-white md:p-20">
          <div className="grid gap-16 lg:grid-cols-2">
            <div>
              <h2 className="text-sm font-black uppercase tracking-[0.3em] text-teal-400">{copy.home.capabilities}</h2>
              <p className="mt-4 text-4xl font-black tracking-tight">{copy.home.capabilitiesTitle}</p>
              
              <div className="mt-12 grid gap-8 sm:grid-cols-2">
                {[
                  { title: copy.capabilities[0][0], desc: copy.capabilities[0][1], icon: Mic },
                  { title: copy.capabilities[1][0], desc: copy.capabilities[1][1], icon: Zap },
                  { title: copy.capabilities[2][0], desc: copy.capabilities[2][1], icon: Shield },
                  { title: copy.capabilities[3][0], desc: copy.capabilities[3][1], icon: BarChart3 }
                ].map((f, i) => (
                  <div key={i} className="flex flex-col gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/10 text-teal-400">
                      <f.icon size={20} />
                    </div>
                    <h4 className="font-bold">{f.title}</h4>
                    <p className="text-sm text-slate-400">{f.desc}</p>
                  </div>
                ))}
              </div>
            </div>
            <div className="hidden lg:block">
              <div className="relative h-full overflow-hidden rounded-3xl bg-white/5 border border-white/10 p-4">
                {/* Visual decoration for the dark section */}
                <div className="absolute inset-0 bg-gradient-to-b from-teal-500/10 to-transparent" />
                <div className="relative flex h-full flex-col justify-center gap-4 text-center">
                  <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-full bg-teal-500 shadow-lg shadow-teal-500/20">
                    <Zap size={40} className="text-white" />
                  </div>
                  <p className="text-2xl font-black italic">{copy.home.render}</p>
                  <div className="mx-auto mt-4 flex -space-x-4">
                    {[1, 2, 3, 4].map(i => (
                      <div key={i} className="h-12 w-12 rounded-full border-2 border-slate-900 bg-slate-800" />
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Pricing Section */}
      <PricingSection locale={locale} />

      {/* FAQ Section */}
      <FAQSection />

      {/* Final CTA */}
      <section className="mx-auto max-w-4xl px-6 text-center">
        <h2 className="text-4xl font-black tracking-tight text-slate-950 md:text-5xl">
          {copy.home.finalTitle}
        </h2>
        <p className="mt-6 text-xl text-slate-600">
          {copy.home.finalText}
        </p>
        <div className="mt-10 flex flex-col items-center justify-center gap-4 sm:flex-row">
          <Link
            href={withLocale("/onboarding", locale)}
            className="w-full rounded-full bg-slate-950 px-10 py-4 text-lg font-bold text-white shadow-xl shadow-slate-200 transition-transform hover:scale-105 active:scale-95 sm:w-auto"
          >
            {copy.home.firstClone}
          </Link>
          <Link
            href={withLocale("/dashboard", locale)}
            className="w-full rounded-full border border-slate-200 bg-white px-10 py-4 text-lg font-bold text-slate-700 transition-colors hover:bg-slate-50 sm:w-auto"
          >
            {copy.home.openDashboard}
          </Link>
        </div>
      </section>
    </div>
  );
}
