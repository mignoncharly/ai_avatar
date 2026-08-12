"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { ApiError, apiFetch } from "@/lib/api";
import { useDictionary } from "@/lib/i18n-client";
import type { UserRead } from "@/types/api";

type VerifyEmailStatusProps = {
  token: string;
};

export function VerifyEmailStatus({ token }: VerifyEmailStatusProps) {
  const copy = useDictionary();
  const [status, setStatus] = useState<"checking" | "verified" | "failed">("checking");
  const [message, setMessage] = useState<string>(copy.auth.verifying);

  useEffect(() => {
    let cancelled = false;

    async function verify() {
      if (!token) {
        setStatus("failed");
        setMessage(copy.auth.missingVerifyToken);
        return;
      }

      try {
        await apiFetch<UserRead>("/api/v1/auth/email-verification/confirm", {
          method: "POST",
          body: JSON.stringify({ token }),
        });
        if (!cancelled) {
          setStatus("verified");
          setMessage(copy.auth.verifiedMessage);
        }
      } catch (caughtError) {
        if (!cancelled) {
          setStatus("failed");
          setMessage(caughtError instanceof ApiError ? caughtError.message : copy.auth.verifyFailed);
        }
      }
    }

    verify();
    return () => {
      cancelled = true;
    };
  }, [copy, token]);

  const isVerified = status === "verified";

  return (
    <section className="mx-auto w-full max-w-md rounded-[2rem] border border-slate-200 bg-white/85 p-8 text-center shadow-sm">
      <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">{copy.auth.emailVerification}</p>
      <h1 className="mt-3 text-4xl font-black tracking-tight text-slate-950">
        {isVerified ? copy.auth.verified : status === "failed" ? copy.auth.linkFailed : copy.auth.checkingLink}
      </h1>
      <p className="mt-5 rounded-2xl bg-slate-50 px-4 py-3 text-sm font-semibold text-slate-700">{message}</p>
      <Link
        href={isVerified ? "/dashboard" : "/login"}
        className="mt-7 inline-flex rounded-full bg-slate-950 px-6 py-3 text-sm font-bold text-white transition hover:bg-teal-700"
      >
        {isVerified ? copy.auth.goDashboard : copy.auth.backToLogin}
      </Link>
    </section>
  );
}
