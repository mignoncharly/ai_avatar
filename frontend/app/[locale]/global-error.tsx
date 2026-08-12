"use client";

import { useEffect } from "react";

import { reportClientError } from "@/lib/error-reporting";
import { currentBrowserLocale, getDictionary } from "@/lib/i18n";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  const locale = currentBrowserLocale();
  const copy = getDictionary(locale);
  useEffect(() => {
    reportClientError(error);
  }, [error]);

  return (
    <html lang={locale}>
      <body>
        <main className="mx-auto flex min-h-screen max-w-3xl flex-col justify-center px-6">
          <section className="rounded-3xl border border-red-100 bg-red-50 p-8 text-red-800 shadow-sm">
            <p className="text-sm font-semibold uppercase tracking-[0.3em]">{copy.errors.appError}</p>
            <h1 className="mt-3 text-4xl font-black">{copy.errors.failed}</h1>
            <p className="mt-3 text-sm font-semibold">
              {copy.errors.captured}
            </p>
            <button
              type="button"
              onClick={reset}
              className="mt-6 rounded-full bg-slate-950 px-5 py-3 text-sm font-bold text-white"
            >
              {copy.errors.tryAgain}
            </button>
          </section>
        </main>
      </body>
    </html>
  );
}
