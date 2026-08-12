"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { CheckCircle2, ArrowRight, Loader2 } from "lucide-react";
import Link from "next/link";
import { formatMessage, useDictionary } from "@/lib/i18n-client";
import { withLocale } from "@/lib/routing";
import { usePathname } from "next/navigation";
import { localeFromPathname } from "@/lib/routing";

export default function CheckoutSuccessPage() {
  const router = useRouter();
  const pathname = usePathname();
  const locale = localeFromPathname(pathname);
  const copy = useDictionary();
  const [countdown, setCountdown] = useState(8);

  useEffect(() => {
    const interval = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          clearInterval(interval);
          router.push(withLocale("/dashboard", locale));
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(interval);
  }, [router, locale]);

  return (
    <main className="flex min-h-[70vh] items-center justify-center px-6">
      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        className="mx-auto max-w-lg text-center"
      >
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ type: "spring", delay: 0.2, bounce: 0.5 }}
          className="mx-auto mb-8 flex h-24 w-24 items-center justify-center rounded-[2rem] bg-teal-600 text-white shadow-2xl shadow-teal-200"
        >
          <CheckCircle2 size={48} />
        </motion.div>

        <h1 className="text-4xl font-black tracking-tight text-slate-950">
          {copy.checkout.successTitle}
        </h1>
        <p className="mt-4 text-lg font-medium text-slate-600 leading-relaxed">
          {copy.checkout.successText}
        </p>

        <div className="mt-10 flex flex-col items-center gap-4">
          <Link
            href={withLocale("/dashboard", locale)}
            className="flex items-center gap-2 rounded-full bg-slate-950 px-10 py-4 text-base font-black text-white shadow-lg transition-all hover:scale-105"
          >
            {copy.auth.goDashboard} <ArrowRight size={20} />
          </Link>

          <div className="flex items-center gap-2 text-sm font-bold text-slate-400">
            <Loader2 size={14} className="animate-spin" />
            {formatMessage(copy.checkout.redirecting, { count: countdown })}
          </div>
        </div>

        <div className="mt-12 rounded-2xl border border-slate-100 bg-slate-50 p-6">
          <p className="text-xs font-black uppercase tracking-widest text-slate-400 mb-2">{copy.checkout.nextTitle}</p>
          <p className="text-sm font-medium text-slate-600 leading-relaxed">
            {copy.checkout.nextText}
          </p>
        </div>
      </motion.div>
    </main>
  );
}
