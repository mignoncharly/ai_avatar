import { Suspense } from "react";
import Link from "next/link";

import { AuthForm } from "@/components/auth/AuthForm";
import { getDictionary } from "@/lib/i18n";

export default function SignupPage({
  searchParams,
  params,
}: {
  searchParams: { redirect?: string; plan?: string };
  params: { locale: string };
}) {
  const copy = getDictionary(params.locale);
  const queryString =
    searchParams.redirect && searchParams.plan
      ? `?redirect=${searchParams.redirect}&plan=${searchParams.plan}`
      : "";

  return (
    <main className="grid min-h-[70vh] place-items-center">
      <div className="w-full">
        <Suspense>
          <AuthForm mode="signup" />
        </Suspense>
        <p className="mt-5 text-center text-sm font-semibold text-slate-600">
          {copy.auth.haveAccount}{" "}
          <Link href={`/login${queryString}`} className="text-teal-700 hover:text-slate-950">
            {copy.nav.login}
          </Link>
        </p>
      </div>
    </main>
  );
}
