"use client";

import { FormEvent, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";

import { ApiError, apiFetch, authHeaders } from "@/lib/api";
import { getStoredToken, storeAuthSession } from "@/lib/auth";
import { useDictionary } from "@/lib/i18n-client";
import type { AuthResponse, CheckoutSessionResponse } from "@/types/api";

type AuthMode = "login" | "signup";

type AuthFormProps = {
  mode: AuthMode;
  onSuccess?: (auth: AuthResponse) => void | Promise<void>;
};

export function AuthForm({ mode, onSuccess }: AuthFormProps) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const copy = useDictionary();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      const auth = await apiFetch<AuthResponse>(`/api/v1/auth/${mode}`, {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      storeAuthSession(auth);

      if (onSuccess) {
        await onSuccess(auth);
        return;
      }

      // Check if user came from the pricing page with a plan to checkout
      const redirectType = searchParams.get("redirect");
      const planCode = searchParams.get("plan");

      if (redirectType === "checkout" && planCode) {
        try {
          const origin = window.location.origin;
          const token = getStoredToken();
          const checkout = await apiFetch<CheckoutSessionResponse>(
            "/api/v1/billing/checkout/subscription",
            {
              method: "POST",
              headers: token ? authHeaders(token) : undefined,
              body: JSON.stringify({
                plan_code: planCode,
                success_url: `${origin}/checkout-success`,
                cancel_url: `${origin}/checkout-cancelled`,
              }),
            }
          );
          window.location.href = checkout.checkout_url;
          return;
        } catch {
          // If checkout fails, fall through to dashboard
        }
      }

      router.push("/dashboard");
    } catch (caughtError) {
      if (caughtError instanceof ApiError) {
        setError(caughtError.message);
      } else {
        setError(copy.auth.authFailed);
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  const title = mode === "login" ? copy.auth.login : copy.auth.signup;
  const buttonLabel = isSubmitting ? copy.auth.working : title;

  return (
    <form
      onSubmit={handleSubmit}
      className="mx-auto w-full max-w-md rounded-[2rem] border border-slate-200 bg-white/85 p-8 shadow-sm"
    >
      <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">
        {copy.auth.secureAccess}
      </p>
      <h1 className="mt-3 text-4xl font-black tracking-tight text-slate-950">{title}</h1>
      <p className="mt-3 text-slate-600">
        {copy.auth.intro}
      </p>

      <label className="mt-8 block text-sm font-bold text-slate-700" htmlFor="email">
        {copy.common.email}
      </label>
      <input
        id="email"
        type="email"
        required
        value={email}
        onChange={(event) => setEmail(event.target.value)}
        className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-slate-950 outline-none ring-teal-600 transition focus:ring-2"
      />

      <label className="mt-5 block text-sm font-bold text-slate-700" htmlFor="password">
        {copy.common.password}
      </label>
      <input
        id="password"
        type="password"
        required
        minLength={8}
        maxLength={72}
        value={password}
        onChange={(event) => setPassword(event.target.value)}
        className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-slate-950 outline-none ring-teal-600 transition focus:ring-2"
      />

      {error ? (
        <p className="mt-5 rounded-2xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">
          {error}
        </p>
      ) : null}

      <button
        type="submit"
        disabled={isSubmitting}
        className="mt-7 w-full rounded-full bg-slate-950 px-6 py-3 text-sm font-bold text-white transition hover:bg-teal-700 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {buttonLabel}
      </button>
      {mode === "login" ? (
        <p className="mt-5 text-center text-sm font-semibold text-slate-600">
          <Link href="/forgot-password" className="text-teal-700 hover:text-slate-950">
            {copy.auth.forgotPassword}
          </Link>
        </p>
      ) : null}
    </form>
  );
}
