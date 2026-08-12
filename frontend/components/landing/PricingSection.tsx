"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { Check, Sparkles, Loader2 } from "lucide-react";
import { withLocale } from "@/lib/routing";
import { getStoredToken } from "@/lib/auth";
import { apiFetch, authHeaders } from "@/lib/api";
import { formatMessage, useDictionary } from "@/lib/i18n-client";
import type { CheckoutSessionResponse } from "@/types/api";

export function PricingSection({ locale }: { locale: string }) {
  const router = useRouter();
  const copy = useDictionary();
  const [loadingPlan, setLoadingPlan] = useState<string | null>(null);
  const plans = [
    {
      code: "starter",
      price: "19",
      name: copy.pricing.plans.starter[0],
      description: copy.pricing.plans.starter[1],
      cta: copy.pricing.plans.starter[2],
      features: [
        formatMessage(copy.pricing.features.clones, { count: 2 }),
        formatMessage(copy.pricing.features.videos, { count: 10 }),
        formatMessage(copy.pricing.features.credits, { count: 30 }),
        copy.pricing.features.standard,
        copy.pricing.features.emailSupport,
      ],
      popular: false,
    },
    {
      code: "creator",
      price: "49",
      name: copy.pricing.plans.creator[0],
      description: copy.pricing.plans.creator[1],
      cta: copy.pricing.plans.creator[2],
      features: [
        formatMessage(copy.pricing.features.clones, { count: 5 }),
        formatMessage(copy.pricing.features.videos, { count: 40 }),
        formatMessage(copy.pricing.features.credits, { count: 120 }),
        copy.pricing.features.fullHd,
        copy.pricing.features.priority,
        copy.pricing.features.noWatermark,
      ],
      popular: true,
    },
    {
      code: "pro",
      price: "149",
      name: copy.pricing.plans.pro[0],
      description: copy.pricing.plans.pro[1],
      cta: copy.pricing.plans.pro[2],
      features: [
        formatMessage(copy.pricing.features.clones, { count: 15 }),
        formatMessage(copy.pricing.features.videos, { count: 150 }),
        formatMessage(copy.pricing.features.credits, { count: 500 }),
        copy.pricing.features.fullHd,
        copy.pricing.features.dedicated,
        copy.pricing.features.noWatermark,
        copy.pricing.features.api,
      ],
      popular: false,
    },
  ];

  async function handlePlanClick(planCode: string) {
    const token = getStoredToken();

    if (!token) {
      // Not logged in: redirect to login with plan info so checkout triggers after auth
      router.push(withLocale(`/login?redirect=checkout&plan=${planCode}`, locale));
      return;
    }

    // Already logged in: go straight to Stripe checkout
    try {
      setLoadingPlan(planCode);
      const origin = window.location.origin;
      const response = await apiFetch<CheckoutSessionResponse>(
        "/api/v1/billing/checkout/subscription",
        {
          method: "POST",
          headers: authHeaders(token),
          body: JSON.stringify({
            plan_code: planCode,
            success_url: `${origin}/${locale}/checkout-success`,
            cancel_url: `${origin}/${locale}/checkout-cancelled`,
          }),
        }
      );
      window.location.assign(response.checkout_url);
    } catch {
      // Fallback: send to dashboard billing page
      router.push(withLocale("/dashboard/billing", locale));
    } finally {
      setLoadingPlan(null);
    }
  }

  return (
    <section id="pricing" className="scroll-mt-24 mx-auto max-w-7xl px-6">
      <div className="text-center mb-16">
        <h2 className="text-sm font-black uppercase tracking-[0.3em] text-teal-600">{copy.pricing.title}</h2>
        <p className="mt-4 text-4xl font-black tracking-tight text-slate-950 md:text-5xl">
          {copy.pricing.subtitle}
        </p>
      </div>

      <div className="grid gap-8 lg:grid-cols-3">
        {plans.map((plan, idx) => (
          <motion.div
            key={plan.name}
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ delay: idx * 0.1 }}
            className={`relative flex flex-col rounded-[2.5rem] border p-8 shadow-sm transition-all hover:shadow-xl ${
              plan.popular 
                ? "border-teal-200 bg-white ring-4 ring-teal-50" 
                : "border-slate-100 bg-white"
            }`}
          >
            {plan.popular && (
              <div className="absolute -top-5 left-1/2 -translate-x-1/2 flex items-center gap-1 rounded-full bg-teal-600 px-4 py-1 text-xs font-black uppercase tracking-widest text-white shadow-lg">
                <Sparkles size={12} />
                {copy.pricing.popular}
              </div>
            )}

            <div className="mb-8">
              <h3 className={`text-xl font-black ${plan.popular ? "text-teal-600" : "text-slate-900"}`}>
                {plan.name}
              </h3>
              <div className="mt-4 flex items-baseline gap-1">
                <span className="text-4xl font-black text-slate-950">${plan.price}</span>
                <span className="text-slate-500 font-bold">{copy.pricing.monthly}</span>
              </div>
              <p className="mt-4 text-sm text-slate-600 leading-relaxed">
                {plan.description}
              </p>
            </div>

            <ul className="flex-1 space-y-4 mb-8">
              {plan.features.map((feature) => (
                <li key={feature} className="flex items-center gap-3 text-sm font-medium text-slate-600">
                  <div className={`flex h-5 w-5 items-center justify-center rounded-full ${plan.popular ? "bg-teal-100 text-teal-600" : "bg-slate-100 text-slate-600"}`}>
                    <Check size={12} />
                  </div>
                  {feature}
                </li>
              ))}
            </ul>

            <button
              type="button"
              onClick={() => handlePlanClick(plan.code)}
              disabled={loadingPlan !== null}
              className={`flex h-14 w-full items-center justify-center gap-2 rounded-full text-base font-black transition-all hover:scale-105 active:scale-95 disabled:opacity-60 ${
                plan.popular
                  ? "bg-teal-600 text-white shadow-lg shadow-teal-100"
                  : "bg-slate-950 text-white shadow-lg shadow-slate-100"
              }`}
            >
              {loadingPlan === plan.code ? (
                <><Loader2 size={18} className="animate-spin" /> {copy.auth.working}</>
              ) : (
                plan.cta
              )}
            </button>
          </motion.div>
        ))}
      </div>

      <div className="mt-12 text-center">
        <p className="text-sm font-bold text-slate-400">
          {copy.footer.secure}. {copy.pricing.custom}{" "}
          <a href={`mailto:${copy.common.supportEmail}`} className="text-teal-600 underline underline-offset-4 decoration-2">{copy.pricing.contact}</a>
        </p>
      </div>
    </section>
  );
}
