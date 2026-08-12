"use client";

import { motion } from "framer-motion";
import { XCircle, ArrowLeft } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useDictionary } from "@/lib/i18n-client";
import { localeFromPathname, withLocale } from "@/lib/routing";

export default function CheckoutCancelledPage() {
  const pathname = usePathname();
  const locale = localeFromPathname(pathname);
  const copy = useDictionary();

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
          className="mx-auto mb-8 flex h-24 w-24 items-center justify-center rounded-[2rem] bg-slate-100 text-slate-400"
        >
          <XCircle size={48} />
        </motion.div>

        <h1 className="text-4xl font-black tracking-tight text-slate-950">
          {copy.checkout.cancelledTitle}
        </h1>
        <p className="mt-4 text-lg font-medium text-slate-600 leading-relaxed">
          {copy.checkout.cancelledText}
        </p>

        <div className="mt-10 flex flex-col items-center gap-4">
          <Link
            href={withLocale("/", locale)}
            className="flex items-center gap-2 rounded-full bg-slate-950 px-10 py-4 text-base font-black text-white shadow-lg transition-all hover:scale-105"
          >
            <ArrowLeft size={20} /> {copy.checkout.backHome}
          </Link>

          <Link
            href={`${withLocale("/", locale)}#pricing`}
            className="text-sm font-bold text-teal-600 underline underline-offset-4 decoration-2"
          >
            {copy.checkout.viewPricing}
          </Link>
        </div>
      </motion.div>
    </main>
  );
}
