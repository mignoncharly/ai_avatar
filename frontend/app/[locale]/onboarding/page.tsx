"use client";

import { useCallback, useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { 
  Check,
  CheckCircle2, 
  CreditCard,
  Loader2,
  Video,
  Mic,
  ShieldCheck,
  Layout,
  Play,
  LogIn,
  Sparkles,
  UserPlus
} from "lucide-react";

import { AuthForm } from "@/components/auth/AuthForm";
import { OnboardingStepper } from "@/components/onboarding/OnboardingStepper";
import { 
  Step1Welcome, 
  Step2Intent, 
  Step3TrainingVideo, 
  Step4VoiceAudio, 
  Step5Consent, 
  Step6Review, 
  Step7AvatarProgress, 
  Step8AvatarReady, 
  Step9VideoSetup, 
  Step10VideoPreview, 
  Step11VideoProgress, 
  Step12Result 
} from "@/components/onboarding/StepComponents";
import { ApiError, apiFetch, authHeaders } from "@/lib/api";
import { getStoredToken } from "@/lib/auth";
import { localeFromPathname } from "@/lib/routing";
import type { BillingSummary, CheckoutSessionResponse, PlanRead } from "@/types/api";

export type OnboardingData = {
  intent: string;
  trainingVideo: File | null;
  voiceAudio: File | null;
  consentVideo: File | null;
  cloneName: string;
  avatarId: string | null;
  videoId: string | null;
  videoInputType: "topic" | "script";
  videoPrompt: string;
  videoTone: string;
  script: string;
  videoUrl: string | null;
};

const STEPS = [
  { id: 1, label: "Welcome", icon: Play },
  { id: 2, label: "Intent", icon: Layout },
  { id: 3, label: "Training Video", icon: Video },
  { id: 4, label: "Voice", icon: Mic },
  { id: 5, label: "Consent", icon: ShieldCheck },
  { id: 6, label: "Review", icon: CheckCircle2 },
  { id: 7, label: "Creation", icon: Loader2 },
];

export default function OnboardingPage() {
  const router = useRouter();
  const pathname = usePathname();
  const locale = localeFromPathname(pathname);
  const [currentStep, setCurrentStep] = useState(1);
  const [authMode, setAuthMode] = useState<"signup" | "login">("signup");
  const [showAuthStep, setShowAuthStep] = useState(false);
  const [showPaywall, setShowPaywall] = useState(false);
  const [data, setData] = useState<OnboardingData>({
    intent: "",
    trainingVideo: null,
    voiceAudio: null,
    consentVideo: null,
    cloneName: "My AI Avatar",
    avatarId: null,
    videoId: null,
    videoInputType: "topic",
    videoPrompt: "",
    videoTone: "Professional",
    script: "",
    videoUrl: null,
  });

  const nextStep = () => setCurrentStep((prev) => Math.min(prev + 1, 12));
  const prevStep = () => setCurrentStep((prev) => Math.max(prev - 1, 1));

  const updateData = (updates: Partial<OnboardingData>) => {
    setData((prev) => ({ ...prev, ...updates }));
  };

  const startAvatarCreation = () => {
    if (getStoredToken()) {
      nextStep();
      return;
    }

    setAuthMode("signup");
    setShowAuthStep(true);
  };

  const goToDashboard = () => {
    if (getStoredToken()) {
      router.push("/dashboard");
      return;
    }

    setCurrentStep(6);
    setAuthMode("signup");
    setShowAuthStep(true);
  };

  return (
    <div className="min-h-screen bg-slate-50/50">
      <header className="sticky top-0 z-50 border-b border-slate-200 bg-white/80 backdrop-blur-md">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-950 text-white shadow-sm">
              <span className="text-sm font-black">I</span>
            </div>
            <span className="text-sm font-black tracking-tight text-slate-950">ItsMe</span>
          </div>
          
          <div className="hidden md:block">
            <OnboardingStepper currentStep={currentStep} steps={STEPS} />
          </div>

          {currentStep === 8 && showPaywall ? (
            <div className="w-8" />
          ) : (
            <button
              onClick={goToDashboard}
              className="text-sm font-bold text-slate-500 hover:text-slate-950 transition-colors"
            >
              Exit
            </button>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-6 py-12 md:py-20">
        <AnimatePresence mode="wait">
          <motion.div
            key={currentStep}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.3 }}
          >
            {currentStep === 1 && <Step1Welcome onNext={nextStep} />}
            {currentStep === 2 && <Step2Intent data={data} onUpdate={updateData} onNext={nextStep} onBack={prevStep} />}
            {currentStep === 3 && <Step3TrainingVideo data={data} onUpdate={updateData} onNext={nextStep} onBack={prevStep} />}
            {currentStep === 4 && <Step4VoiceAudio data={data} onUpdate={updateData} onNext={nextStep} onBack={prevStep} />}
            {currentStep === 5 && <Step5Consent data={data} onUpdate={updateData} onNext={nextStep} onBack={prevStep} />}
            {currentStep === 6 && showAuthStep && (
              <OnboardingAuthStep
                mode={authMode}
                onModeChange={setAuthMode}
                onBack={() => setShowAuthStep(false)}
                onSuccess={() => {
                  setShowAuthStep(false);
                  nextStep();
                }}
              />
            )}
            {currentStep === 6 && !showAuthStep && <Step6Review data={data} onNext={startAvatarCreation} onBack={prevStep} />}
            {currentStep === 7 && (
              <Step7AvatarProgress
                data={data}
                onUpdate={updateData}
                onNext={() => {
                  setShowPaywall(true);
                  nextStep();
                }}
              />
            )}
            {currentStep === 8 && showPaywall && (
              <OnboardingPaywall
                locale={locale}
                onUnlocked={() => {
                  setShowPaywall(false);
                  nextStep();
                }}
              />
            )}
            {currentStep === 8 && !showPaywall && <Step8AvatarReady data={data} onNext={nextStep} />}
            {currentStep === 9 && <Step9VideoSetup data={data} onUpdate={updateData} onNext={nextStep} onBack={prevStep} />}
            {currentStep === 10 && <Step10VideoPreview data={data} onUpdate={updateData} onNext={nextStep} onBack={prevStep} />}
            {currentStep === 11 && <Step11VideoProgress data={data} onUpdate={updateData} onNext={nextStep} />}
            {currentStep === 12 && <Step12Result data={data} />}
          </motion.div>
        </AnimatePresence>
      </main>

      {/* Persistent Save Button (Optional) */}
      {currentStep > 1 && currentStep < 7 && (
        <div className="fixed bottom-8 right-8 hidden md:block">
          <button 
            onClick={goToDashboard}
            className="rounded-full bg-white px-6 py-3 text-sm font-bold text-slate-600 shadow-lg border border-slate-200 hover:bg-slate-50 transition-colors"
          >
            Save and finish later
          </button>
        </div>
      )}
    </div>
  );
}

function OnboardingAuthStep({
  mode,
  onModeChange,
  onBack,
  onSuccess,
}: {
  mode: "signup" | "login";
  onModeChange: (mode: "signup" | "login") => void;
  onBack: () => void;
  onSuccess: () => void;
}) {
  return (
    <div className="mx-auto flex max-w-2xl flex-col items-center">
      <div className="mb-8 text-center">
        <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-[1.5rem] bg-teal-50 text-teal-700">
          {mode === "signup" ? <UserPlus size={30} /> : <LogIn size={30} />}
        </div>
        <h1 className="text-3xl font-black tracking-tight text-slate-950">Save your setup</h1>
        <p className="mt-4 max-w-lg text-slate-600">
          Create an account or log in to securely upload your files and start avatar creation.
        </p>
      </div>

      <div className="mb-6 grid w-full max-w-md grid-cols-2 rounded-full bg-slate-100 p-1">
        {(["signup", "login"] as const).map((option) => (
          <button
            key={option}
            type="button"
            onClick={() => onModeChange(option)}
            className={`rounded-full px-4 py-2 text-sm font-bold transition ${
              mode === option ? "bg-white text-slate-950 shadow-sm" : "text-slate-500 hover:text-slate-800"
            }`}
          >
            {option === "signup" ? "Create account" : "Log in"}
          </button>
        ))}
      </div>

      <AuthForm mode={mode} onSuccess={onSuccess} />

      <button type="button" onClick={onBack} className="mt-8 text-sm font-bold text-slate-400 hover:text-slate-700">
        Back to review
      </button>
    </div>
  );
}

function OnboardingPaywall({ locale, onUnlocked }: { locale: string; onUnlocked: () => void }) {
  const [plans, setPlans] = useState<PlanRead[]>([]);
  const [summary, setSummary] = useState<BillingSummary | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadingPlan, setLoadingPlan] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadBilling = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setError("Create an account or log in before choosing a plan.");
      setIsLoading(false);
      return;
    }

    try {
      setIsLoading(true);
      const [planList, billingSummary] = await Promise.all([
        apiFetch<PlanRead[]>("/api/v1/billing/plans"),
        apiFetch<BillingSummary>("/api/v1/billing/summary", { headers: authHeaders(token) }),
      ]);
      setPlans(planList.filter((plan) => plan.code !== "free"));
      setSummary(billingSummary);
      setError(null);

      if (billingSummary.plan !== "free" && ["active", "trialing"].includes(billingSummary.subscription_status)) {
        onUnlocked();
      }
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Unable to load billing options.");
    } finally {
      setIsLoading(false);
    }
  }, [onUnlocked]);

  useEffect(() => {
    const timeout = window.setTimeout(() => void loadBilling(), 0);
    return () => window.clearTimeout(timeout);
  }, [loadBilling]);

  async function startCheckout(planCode: string) {
    const token = getStoredToken();
    if (!token) {
      setError("Log in again before choosing a plan.");
      return;
    }

    try {
      setError(null);
      setLoadingPlan(planCode);
      const origin = window.location.origin;
      const response = await apiFetch<CheckoutSessionResponse>("/api/v1/billing/checkout/subscription", {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify({
          plan_code: planCode,
          success_url: `${origin}/${locale}/checkout-success`,
          cancel_url: `${origin}/${locale}/onboarding`,
        }),
      });
      window.location.assign(response.checkout_url);
    } catch (caughtError) {
      if (caughtError instanceof ApiError) {
        setError(caughtError.message);
      } else {
        setError("Checkout could not be started.");
      }
      setLoadingPlan(null);
    }
  }

  const trialEligible = summary?.trial_eligible ?? false;
  const trialDays = summary?.trial_days ?? 7;

  return (
    <div className="mx-auto flex max-w-5xl flex-col items-center">
      <div className="text-center">
        <div className="mx-auto mb-6 flex h-20 w-20 items-center justify-center rounded-[2rem] bg-teal-600 text-white shadow-xl shadow-teal-100">
          <CreditCard size={36} />
        </div>
        <p className="text-sm font-black uppercase tracking-[0.3em] text-teal-700">Avatar ready</p>
        <h1 className="mt-3 text-4xl font-black tracking-tight text-slate-950">Choose a plan to continue</h1>
        <p className="mx-auto mt-4 max-w-2xl text-slate-600">
          Your setup is saved. Start a plan to unlock video generation, downloads, and the dashboard.
        </p>
      </div>

      {trialEligible ? (
        <div className="mt-8 flex items-center gap-3 rounded-full border border-teal-100 bg-teal-50 px-5 py-3 text-sm font-bold text-teal-800">
          <Sparkles size={18} />
          Free {trialDays}-day trial available for this account
        </div>
      ) : null}

      {error ? (
        <div className="mt-8 w-full max-w-2xl rounded-2xl border border-red-100 bg-red-50 p-4 text-sm font-bold text-red-700">
          {error}
        </div>
      ) : null}

      <div className="mt-10 grid w-full gap-4 lg:grid-cols-3">
        {isLoading ? (
          <div className="col-span-full flex items-center justify-center py-16 text-teal-700">
            <Loader2 className="h-8 w-8 animate-spin" />
          </div>
        ) : (
          plans.map((plan) => (
            <article
              key={plan.code}
              className={`flex flex-col rounded-[2rem] border bg-white p-6 shadow-sm ${
                plan.code === "creator" ? "border-teal-200 ring-4 ring-teal-50" : "border-slate-200"
              }`}
            >
              {plan.code === "creator" ? (
                <div className="mb-4 flex w-fit items-center gap-1 rounded-full bg-teal-600 px-3 py-1 text-xs font-black uppercase tracking-widest text-white">
                  <Sparkles size={12} /> Popular
                </div>
              ) : null}

              <h2 className="text-2xl font-black text-slate-950">{plan.name}</h2>
              <div className="mt-4 flex items-baseline gap-1">
                <span className="text-4xl font-black text-slate-950">${(plan.monthly_price_cents / 100).toFixed(0)}</span>
                <span className="text-sm font-bold text-slate-500">/month</span>
              </div>

              <dl className="mt-6 flex-1 space-y-3 text-sm text-slate-600">
                <PaywallFeature label={`${formatLimit(plan.included_video_count)} videos per month`} />
                <PaywallFeature label={`${formatLimit(plan.included_avatar_count)} avatars`} />
                <PaywallFeature label={`${formatLimit(plan.included_voice_minutes)} voice minutes`} />
                <PaywallFeature label={`${plan.max_resolution} exports`} />
                <PaywallFeature label={plan.watermark_enabled ? "Watermark included" : "No watermark"} />
              </dl>

              <button
                type="button"
                disabled={loadingPlan !== null}
                onClick={() => void startCheckout(plan.code)}
                className={`mt-8 flex h-12 items-center justify-center gap-2 rounded-full px-5 text-sm font-black text-white transition hover:scale-105 disabled:cursor-not-allowed disabled:opacity-60 ${
                  plan.code === "creator" ? "bg-teal-600 shadow-lg shadow-teal-100" : "bg-slate-950 shadow-lg shadow-slate-100"
                }`}
              >
                {loadingPlan === plan.code ? (
                  <>
                    <Loader2 size={18} className="animate-spin" /> Redirecting...
                  </>
                ) : trialEligible ? (
                  `Start free ${trialDays}-day trial`
                ) : (
                  "Subscribe"
                )}
              </button>
            </article>
          ))
        )}
      </div>
    </div>
  );
}

function PaywallFeature({ label }: { label: string }) {
  return (
    <div className="flex items-center gap-3">
      <div className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-teal-50 text-teal-700">
        <Check size={12} strokeWidth={4} />
      </div>
      <span className="font-semibold">{label}</span>
    </div>
  );
}

function formatLimit(value: number | null) {
  return value === null ? "Unlimited" : String(value);
}
