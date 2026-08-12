"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";

import { ApiError, apiFetch } from "@/lib/api";
import { useDictionary } from "@/lib/i18n-client";

type ResetPasswordFormProps = {
  token: string;
};

export function ResetPasswordForm({ token }: ResetPasswordFormProps) {
  const copy = useDictionary();
  const [password, setPassword] = useState("");
  const [status, setStatus] = useState<"idle" | "reset">("idle");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      await apiFetch<{ status: string }>("/api/v1/auth/password-reset/confirm", {
        method: "POST",
        body: JSON.stringify({ token, new_password: password }),
      });
      setStatus("reset");
      setPassword("");
    } catch (caughtError) {
      setError(caughtError instanceof ApiError ? caughtError.message : copy.auth.resetFailed);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="mx-auto w-full max-w-md rounded-[2rem] border border-slate-200 bg-white/85 p-8 shadow-sm"
    >
      <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">{copy.auth.accountRecovery}</p>
      <h1 className="mt-3 text-4xl font-black tracking-tight text-slate-950">{copy.auth.choosePassword}</h1>
      <p className="mt-3 text-slate-600">
        {copy.auth.resetIntro}
      </p>

      <label className="mt-8 block text-sm font-bold text-slate-700" htmlFor="password">
        {copy.auth.newPassword}
      </label>
      <input
        id="password"
        type="password"
        required
        minLength={8}
        maxLength={72}
        value={password}
        onChange={(event) => setPassword(event.target.value)}
        disabled={!token || status === "reset"}
        className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-slate-950 outline-none ring-teal-600 transition focus:ring-2 disabled:bg-slate-100"
      />

      {!token ? (
        <p className="mt-5 rounded-2xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">
          {copy.auth.missingResetToken}
        </p>
      ) : null}
      {status === "reset" ? (
        <p className="mt-5 rounded-2xl bg-teal-50 px-4 py-3 text-sm font-semibold text-teal-800">
          {copy.auth.resetDone}
        </p>
      ) : null}
      {error ? (
        <p className="mt-5 rounded-2xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</p>
      ) : null}

      <button
        type="submit"
        disabled={isSubmitting || !token || status === "reset"}
        className="mt-7 w-full rounded-full bg-slate-950 px-6 py-3 text-sm font-bold text-white transition hover:bg-teal-700 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {isSubmitting ? copy.auth.resetting : copy.auth.resetPassword}
      </button>
      <p className="mt-5 text-center text-sm font-semibold text-slate-600">
        <Link href="/login" className="text-teal-700 hover:text-slate-950">
            {copy.auth.backToLogin}
        </Link>
      </p>
    </form>
  );
}
