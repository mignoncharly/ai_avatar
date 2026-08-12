"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { Menu, X } from "lucide-react";

import { AuthStatus } from "@/components/auth/AuthStatus";
import { Footer } from "@/components/layout/Footer";
import { useDictionary } from "@/lib/i18n-client";
import { localeFromPathname, withLocale } from "@/lib/routing";

export function AppShell({ children }: Readonly<{ children: React.ReactNode }>) {
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const pathname = usePathname();
  const locale = localeFromPathname(pathname);
  const copy = useDictionary();
  const isHomePage = pathname === withLocale("/", locale);
  const dashboardNavItems = [
    { href: "/dashboard", label: copy.common.dashboard },
    { href: "/dashboard/create-clone", label: copy.common.createClone },
    { href: "/dashboard/clones", label: copy.common.myClones },
    { href: "/dashboard/generate", label: copy.common.generate },
    { href: "/dashboard/history", label: copy.common.history },
    { href: "/dashboard/templates", label: copy.common.templates },
  ];
  const landingNavItems = [
    { href: "/#how-it-works", label: copy.nav.howItWorks },
    { href: "/#pricing", label: copy.nav.pricing },
    { href: "/#faq", label: copy.nav.faq },
  ];
  const navItems = isHomePage ? landingNavItems : dashboardNavItems;
  const languageHref = (targetLocale: string) => {
    const withoutLocale = pathname.replace(/^\/(fr|en|de)(?=\/|$)/, "") || "/";
    return withLocale(withoutLocale, targetLocale);
  };

  // Close menu on navigation (using state-during-render pattern)
  const [prevPathname, setPrevPathname] = useState(pathname);
  if (pathname !== prevPathname) {
    setPrevPathname(pathname);
    setIsMenuOpen(false);
  }

  // Prevent scroll when menu is open
  useEffect(() => {
    if (isMenuOpen) {
      document.body.style.overflow = "hidden";
    } else {
      document.body.style.overflow = "unset";
    }
    return () => {
      document.body.style.overflow = "unset";
    };
  }, [isMenuOpen]);

  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-50 w-full border-b border-slate-200 bg-white/80 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 md:px-8">
          <Link 
            href={withLocale("/", locale)} 
            onClick={() => setIsMenuOpen(false)}
            className="group flex items-center gap-3"
          >
            <div className="relative h-10 w-10 overflow-hidden rounded-xl bg-slate-950 shadow-md shadow-slate-200 transition-transform group-hover:scale-105">
              <Image 
                src="/logo.png" 
                alt="ItsMe" 
                fill
                sizes="40px"
                className="object-cover"
                priority
              />
            </div>
            <span className="text-xl font-black tracking-tight text-slate-950">
              Its<span className="text-teal-600">Me</span>
            </span>
          </Link>

          {/* Desktop Nav */}
          <div className="hidden items-center gap-6 lg:flex">
            <nav className="flex items-center gap-1 text-sm font-bold">
              {navItems.map((item) => {
                const localizedHref = withLocale(item.href, locale);
                const isActive = pathname === localizedHref;
                return (
                  <Link
                    key={item.href}
                    href={localizedHref}
                    className={`relative rounded-full px-4 py-2 transition-colors hover:text-slate-950 ${
                      isActive ? "text-slate-950" : "text-slate-500"
                    }`}
                  >
                    {isActive && (
                      <motion.div
                        layoutId="nav-pill"
                        className="absolute inset-0 z-0 rounded-full bg-slate-100"
                        transition={{ type: "spring", duration: 0.5 }}
                      />
                    )}
                    <span className="relative z-10">{item.label}</span>
                  </Link>
                );
              })}
            </nav>
            <div className="flex items-center rounded-full border border-slate-200 bg-white p-1 text-xs font-black uppercase text-slate-500">
              {["fr", "en", "de"].map((targetLocale) => (
                <Link
                  key={targetLocale}
                  href={languageHref(targetLocale)}
                  className={`rounded-full px-2.5 py-1 transition-colors ${
                    locale === targetLocale ? "bg-slate-950 text-white" : "hover:bg-slate-100"
                  }`}
                >
                  {targetLocale}
                </Link>
              ))}
            </div>
            <div className="h-6 w-px bg-slate-200" />
            <AuthStatus />
          </div>

          {/* Mobile Toggle */}
          <button
            type="button"
            onClick={() => setIsMenuOpen(!isMenuOpen)}
            className="relative z-50 flex h-10 w-10 items-center justify-center rounded-full border border-slate-200 bg-white text-slate-950 shadow-sm transition-colors hover:bg-slate-50 lg:hidden"
          >
            <span className="sr-only">{copy.nav.toggle}</span>
            {isMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </header>

      <AnimatePresence>
        {isMenuOpen && (
          <motion.div
            initial={{ opacity: 0, x: "100%" }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: "100%" }}
            transition={{ type: "spring", damping: 25, stiffness: 200 }}
            className="fixed inset-0 z-40 flex flex-col bg-white lg:hidden"
          >
            <div className="flex flex-col overflow-y-auto px-6 pb-12 pt-24">
              <nav className="flex flex-col gap-2">
                <p className="mb-2 px-4 text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">
                  {copy.common.navigation}
                </p>
                {navItems.map((item) => {
                  const localizedHref = withLocale(item.href, locale);
                  const isActive = pathname === localizedHref;
                  return (
                    <Link
                      key={item.href}
                      href={localizedHref}
                      onClick={() => setIsMenuOpen(false)}
                      className={`flex items-center rounded-2xl px-4 py-4 text-xl font-bold transition-colors ${
                        isActive
                          ? "bg-slate-950 text-white shadow-lg shadow-slate-200"
                          : "text-slate-600 hover:bg-slate-50"
                      }`}
                    >
                      {item.label}
                    </Link>
                  );
                })}
              </nav>

              <div className="mt-12">
                <p className="mb-4 px-4 text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">
                  {copy.common.account}
                </p>
                <AuthStatus variant="mobile" onNavigate={() => setIsMenuOpen(false)} />
              </div>
              <div className="mt-8 flex gap-2 px-4 text-xs font-black uppercase text-slate-500">
                {["fr", "en", "de"].map((targetLocale) => (
                  <Link
                    key={targetLocale}
                    href={languageHref(targetLocale)}
                    onClick={() => setIsMenuOpen(false)}
                    className={`rounded-full px-3 py-2 ${
                      locale === targetLocale ? "bg-slate-950 text-white" : "bg-slate-100"
                    }`}
                  >
                    {targetLocale}
                  </Link>
                ))}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <main className="mx-auto w-full max-w-7xl flex-1 px-6 py-8 md:px-8">
        {children}
      </main>

      <Footer />
    </div>
  );
}
