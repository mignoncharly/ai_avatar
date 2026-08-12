"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { useDictionary } from "@/lib/i18n-client";
import { CreditPacks } from "@/components/billing/CreditPacks";
import { PricingCards } from "@/components/billing/PricingCards";
import { ApiError, apiFetch, authHeaders } from "@/lib/api";
import { clearAuthSession, getStoredToken } from "@/lib/auth";
import type {
  BillingSummary,
  CheckoutSessionResponse,
  CustomerPortalResponse,
  PlanRead,
} from "@/types/api";

export default function BillingPage() {
  const router = useRouter();
  const dict = useDictionary();
  const [plans, setPlans] = useState<PlanRead[]>([]);
  const [summary, setSummary] = useState<BillingSummary | null>(null);
  const [checkoutStatus, setCheckoutStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isRedirecting, setIsRedirecting] = useState(false);

  const loadBilling = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }

    try {
      setIsLoading(true);
      const [planList, billingSummary] = await Promise.all([
        apiFetch<PlanRead[]>("/api/v1/billing/plans"),
        apiFetch<BillingSummary>("/api/v1/billing/summary", {
          headers: authHeaders(token),
        }),
      ]);
      setPlans(planList);
      setSummary(billingSummary);
      setError(null);
    } catch (caughtError) {
      if (caughtError instanceof ApiError && caughtError.status === 401) {
        clearAuthSession();
        router.push("/login");
        return;
      }
      setError(caughtError instanceof Error ? caughtError.message : "Unable to load billing.");
    } finally {
      setIsLoading(false);
    }
  }, [router]);

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      setCheckoutStatus(new URLSearchParams(window.location.search).get("status"));
      void loadBilling();
    }, 0);
    return () => window.clearTimeout(timeout);
  }, [loadBilling]);

  async function startSubscriptionCheckout(planCode: string) {
    await redirectToCheckout("/api/v1/billing/checkout/subscription", { plan_code: planCode });
  }

  async function startCreditCheckout(packCode: string) {
    await redirectToCheckout("/api/v1/billing/checkout/credits", { pack_code: packCode });
  }

  async function openCustomerPortal() {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }

    try {
      setIsRedirecting(true);
      const response = await apiFetch<CustomerPortalResponse>("/api/v1/billing/customer-portal", {
        method: "POST",
        headers: authHeaders(token),
      });
      window.location.href = response.portal_url;
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Unable to open customer portal.");
      setIsRedirecting(false);
    }
  }

  async function redirectToCheckout(path: string, body: Record<string, string>) {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }

    try {
      setIsRedirecting(true);
      const response = await apiFetch<CheckoutSessionResponse>(path, {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify(body),
      });
      window.location.href = response.checkout_url;
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Checkout could not be started.");
      setIsRedirecting(false);
    }
  }

  return (
    <main className="space-y-8">
      <section className="rounded-3xl border border-slate-200 bg-white/80 p-8 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">{dict.nav.billing}</p>
        <div className="mt-3 flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h1 className="text-4xl font-black text-slate-950">{dict.dashboard.billingTitle}</h1>
            <p className="mt-3 max-w-2xl text-slate-600">
              {dict.dashboard.billingDesc}
            </p>
          </div>
          <button
            type="button"
            disabled={isRedirecting || !summary?.stripe_customer_id}
            onClick={() => void openCustomerPortal()}
            className="rounded-full border border-slate-300 px-5 py-3 text-sm font-bold text-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {dict.dashboard.manageSubscription}
          </button>
        </div>
      </section>

      {checkoutStatus === "success" ? (
        <section className="rounded-3xl border border-teal-100 bg-teal-50 p-5 font-semibold text-teal-800">
          {dict.dashboard.billingSuccess}
        </section>
      ) : null}

      {checkoutStatus === "cancelled" ? (
        <section className="rounded-3xl border border-amber-100 bg-amber-50 p-5 font-semibold text-amber-800">
          {dict.dashboard.billingCancelled}
        </section>
      ) : null}

      {error ? (
        <section className="rounded-3xl border border-red-100 bg-red-50 p-5 font-semibold text-red-700">
          {error}
        </section>
      ) : null}

      <section className="grid gap-4 md:grid-cols-4">
        <BillingMetric label={dict.dashboard.currentPlan} value={summary?.plan ?? dict.common.loading} />
        <BillingMetric label={dict.dashboard.subscription} value={summary?.subscription_status ?? dict.common.loading} />
        <BillingMetric label={dict.dashboard.credits} value={String(summary?.credits_balance ?? 0)} />
        <BillingMetric label={dict.dashboard.monthlyAllowance} value={String(summary?.monthly_credit_allowance ?? 0)} />
      </section>

      <PlanWarnings summary={summary} dict={dict} />

      <section>
        <h2 className="mb-4 text-2xl font-black text-slate-950">{dict.dashboard.subscriptions}</h2>
        <PricingCards
          plans={plans}
          currentPlan={summary?.plan ?? "free"}
          isLoading={isLoading || isRedirecting}
          onSubscribe={(planCode) => void startSubscriptionCheckout(planCode)}
        />
      </section>

      <section>
        <h2 className="mb-4 text-2xl font-black text-slate-950">{dict.dashboard.creditPacks}</h2>
        <CreditPacks
          isLoading={isLoading || isRedirecting}
          onBuy={(packCode) => void startCreditCheckout(packCode)}
        />
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white/85 p-6 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">{dict.dashboard.ledger}</p>
        <h2 className="mt-2 text-2xl font-black text-slate-950">{dict.dashboard.creditTransactions}</h2>
        <div className="mt-5 space-y-3">
          {summary?.credit_transactions.length ? (
            summary.credit_transactions.map((transaction) => (
              <article
                key={transaction.id}
                className="flex flex-col gap-3 rounded-2xl border border-slate-100 bg-slate-50/80 px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
              >
                <div>
                  <p className="font-black text-slate-950">
                    {transaction.amount > 0 ? "+" : ""}
                    {transaction.amount} credits
                  </p>
                  <p className="mt-1 text-sm text-slate-500">
                    {transaction.source} · {new Date(transaction.created_at).toLocaleString()}
                  </p>
                </div>
                <p className="text-sm font-bold text-slate-600">
                  {dict.dashboard.balanceAfter} {transaction.balance_after}
                </p>
              </article>
            ))
          ) : (
            <p className="rounded-2xl border border-dashed border-slate-300 bg-white/60 px-4 py-8 text-center text-sm font-semibold text-slate-500">
              {dict.dashboard.noTransactions}
            </p>
          )}
        </div>
      </section>
    </main>
  );
}

function BillingMetric({ label, value }: { label: string; value: string }) {
  return (
    <article className="rounded-3xl border border-slate-200 bg-white/80 p-5 shadow-sm">
      <p className="text-sm font-semibold uppercase tracking-[0.2em] text-slate-500">{label}</p>
      <p className="mt-3 text-2xl font-black text-slate-950">{value}</p>
    </article>
  );
}

function PlanWarnings({ summary, dict }: { summary: BillingSummary | null; dict: any }) {
  if (!summary) {
    return null;
  }

  const warnings = [];
  if (summary.credits_balance < 10) {
    warnings.push(dict.dashboard.lowCredits);
  }
  if (summary.current_plan?.watermark_enabled) {
    warnings.push(dict.dashboard.watermarkWarning);
  }
  if (summary.subscription_status !== "active" && summary.plan !== "free") {
    warnings.push(dict.dashboard.subscriptionPending);
  }

  if (warnings.length === 0) {
    return null;
  }

  return (
    <section className="rounded-3xl border border-amber-100 bg-amber-50 p-5 text-sm font-semibold text-amber-800">
      {warnings.map((warning) => (
        <p key={warning}>{warning}</p>
      ))}
    </section>
  );
}
