import type { PlanRead } from "@/types/api";

type PricingCardsProps = {
  plans: PlanRead[];
  currentPlan: string;
  isLoading: boolean;
  onSubscribe: (planCode: string) => void;
};

export function PricingCards({ plans, currentPlan, isLoading, onSubscribe }: PricingCardsProps) {
  const visiblePlans = plans.filter((plan) => plan.code !== "free");

  return (
    <section className="grid gap-4 lg:grid-cols-3">
      {visiblePlans.map((plan) => (
        <article
          key={plan.code}
          className={`rounded-3xl border p-6 shadow-sm ${
            plan.code === currentPlan
              ? "border-teal-300 bg-teal-50/80"
              : "border-slate-200 bg-white/85"
          }`}
        >
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-2xl font-black text-slate-950">{plan.name}</h2>
              <p className="mt-2 text-sm font-semibold text-slate-500">{formatPrice(plan.monthly_price_cents)}</p>
            </div>
            {plan.code === currentPlan ? (
              <span className="rounded-full bg-slate-950 px-3 py-1 text-xs font-black uppercase text-white">
                Current
              </span>
            ) : null}
          </div>

          <dl className="mt-6 space-y-3 text-sm text-slate-600">
            <PlanFeature label="Videos" value={formatLimit(plan.included_video_count)} />
            <PlanFeature label="Voice minutes" value={formatLimit(plan.included_voice_minutes)} />
            <PlanFeature label="Avatars" value={formatLimit(plan.included_avatar_count)} />
            <PlanFeature label="Resolution" value={plan.max_resolution} />
            <PlanFeature label="Watermark" value={plan.watermark_enabled ? "Enabled" : "Removed"} />
          </dl>

          <button
            type="button"
            disabled={isLoading || plan.code === currentPlan}
            onClick={() => onSubscribe(plan.code)}
            className="mt-6 w-full rounded-full bg-slate-950 px-5 py-3 text-sm font-bold text-white transition hover:bg-teal-700 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-500"
          >
            {plan.code === currentPlan ? "Active plan" : "Subscribe"}
          </button>
        </article>
      ))}
    </section>
  );
}

function PlanFeature({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-4">
      <dt>{label}</dt>
      <dd className="font-black text-slate-950">{value}</dd>
    </div>
  );
}

function formatPrice(cents: number) {
  return `$${(cents / 100).toFixed(0)}/month`;
}

function formatLimit(value: number | null) {
  return value === null ? "Unlimited" : String(value);
}
