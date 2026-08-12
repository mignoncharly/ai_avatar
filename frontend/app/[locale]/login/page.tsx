import { Suspense } from "react";
import Link from "next/link";

import { AuthForm } from "@/components/auth/AuthForm";
import { getDictionary } from "@/lib/i18n";

export default function LoginPage({
  searchParams,
  params,
}: {
  searchParams: { redirect?: string; plan?: string };
  params: { locale: string };
}) {
  const copy = getDictionary(params.locale);
  // Preserve checkout query params when switching between login and signup
  const queryString =
    searchParams.redirect && searchParams.plan
      ? `?redirect=${searchParams.redirect}&plan=${searchParams.plan}`
      : "";

  return (
    <main className="grid min-h-[70vh] place-items-center">
      <div className="w-full">
        <Suspense>
          <AuthForm mode="login" />
        </Suspense>
        <p className="mt-5 text-center text-sm font-semibold text-slate-600">
          {copy.auth.needAccount}{" "}
          <Link href={`/signup${queryString}`} className="text-teal-700 hover:text-slate-950">
            {copy.nav.signup}
          </Link>
        </p>
      </div>
    </main>
  );
}
