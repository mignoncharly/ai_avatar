"use client";

import { useSyncExternalStore, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { 
  LogOut, 
  Settings, 
  CreditCard, 
  Users, 
  Webhook, 
  Palette, 
  ChevronDown,
  Sparkles,
  User as UserIcon
} from "lucide-react";

import {
  getAuthServerSnapshot,
  getAuthSnapshot,
  logoutAuthSession,
  subscribeToAuthSession,
} from "@/lib/auth";
import { useDictionary } from "@/lib/i18n-client";
import { localeFromPathname, withLocale } from "@/lib/routing";
import type { UserRead } from "@/types/api";

type AuthStatusProps = {
  variant?: "desktop" | "mobile";
  onNavigate?: () => void;
};

export function AuthStatus({ variant = "desktop", onNavigate }: AuthStatusProps) {
  const router = useRouter();
  const pathname = usePathname();
  const locale = localeFromPathname(pathname);
  const copy = useDictionary();
  const [isOpen, setIsOpen] = useState(false);
  const accountLinks = [
    { href: "/dashboard/billing", label: copy.nav.billing, icon: CreditCard },
    { href: "/onboarding", label: copy.nav.onboarding, icon: Sparkles },
    { href: "/dashboard/team", label: copy.nav.team, icon: Users },
    { href: "/dashboard/webhooks", label: copy.nav.webhooks, icon: Webhook },
    { href: "/dashboard/brand", label: copy.nav.brand, icon: Palette },
    { href: "/dashboard/settings", label: copy.nav.settings, icon: Settings },
  ];
  
  const userSnapshot = useSyncExternalStore(
    subscribeToAuthSession,
    getAuthSnapshot,
    getAuthServerSnapshot,
  );
  const user = JSON.parse(userSnapshot) as UserRead | null;

  async function handleLogout() {
    await logoutAuthSession();
    onNavigate?.();
    router.push(withLocale("/login", locale));
  }

  if (!user) {
    return (
      <div className={variant === "mobile" ? "grid gap-3 px-4" : "flex items-center gap-3"}>
        <Link
          onClick={onNavigate}
          className={`px-4 py-2 text-sm font-bold transition-colors hover:text-slate-950 ${
            variant === "mobile" ? "text-slate-600" : "text-slate-500"
          }`}
          href={withLocale("/login", locale)}
        >
          {copy.nav.login}
        </Link>
        <Link
          onClick={onNavigate}
          className="rounded-full bg-slate-950 px-6 py-2.5 text-sm font-bold text-white shadow-lg shadow-slate-200 transition-transform hover:scale-105 active:scale-95"
          href={withLocale("/signup", locale)}
        >
          {copy.nav.signup}
        </Link>
      </div>
    );
  }

  if (variant === "mobile") {
    return (
      <div className="flex flex-col gap-4 px-4">
        <div className="flex items-center gap-4 rounded-3xl border border-slate-100 bg-slate-50/50 p-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-slate-950 text-lg font-black uppercase text-white shadow-md shadow-slate-200">
            {user.email.slice(0, 1)}
          </div>
          <div className="min-w-0">
            <p className="truncate text-base font-black text-slate-900">{user.email}</p>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">{copy.nav.personalAccount}</p>
          </div>
        </div>
        
        <nav className="grid gap-1">
          {accountLinks.map((item) => (
            <Link
              key={item.href}
              href={withLocale(item.href, locale)}
              onClick={onNavigate}
              className="flex items-center gap-3 rounded-2xl px-4 py-4 text-base font-bold text-slate-600 transition-colors hover:bg-slate-50 hover:text-slate-950"
            >
              <item.icon size={20} className="text-slate-400" />
              {item.label}
            </Link>
          ))}
          <button
            type="button"
            onClick={handleLogout}
            className="flex items-center gap-3 rounded-2xl px-4 py-4 text-base font-bold text-red-500 transition-colors hover:bg-red-50"
          >
            <LogOut size={20} />
            {copy.nav.logout}
          </button>
        </nav>
      </div>
    );
  }

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className={`flex items-center gap-3 rounded-full border border-slate-200 bg-white p-1.5 pr-4 transition-all hover:border-slate-300 hover:shadow-md ${
          isOpen ? "ring-2 ring-slate-100" : ""
        }`}
      >
        <div className="flex h-8 w-8 items-center justify-center rounded-full bg-slate-950 text-xs font-black uppercase text-white">
          {user.email.slice(0, 1)}
        </div>
        <span className="max-w-[120px] truncate text-sm font-bold text-slate-700">{user.email}</span>
        <ChevronDown 
          size={16} 
          className={`text-slate-400 transition-transform duration-200 ${isOpen ? "rotate-180" : ""}`} 
        />
      </button>

      <AnimatePresence>
        {isOpen && (
          <>
            <motion.div 
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 z-10" 
              onClick={() => setIsOpen(false)} 
            />
            <motion.div 
              initial={{ opacity: 0, y: 10, scale: 0.95 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 10, scale: 0.95 }}
              transition={{ duration: 0.2 }}
              className="absolute right-0 top-full z-20 mt-3 w-64 overflow-hidden rounded-[2rem] border border-slate-200 bg-white p-2 shadow-xl shadow-slate-200/50"
            >
              <div className="flex items-center gap-3 border-b border-slate-100 px-4 py-4 mb-1">
                <div className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-xl bg-slate-50 text-slate-400">
                  <UserIcon size={20} />
                </div>
                <div className="min-w-0">
                  <p className="truncate text-sm font-black text-slate-900">{user.email}</p>
                  <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400">{copy.nav.proPlan}</p>
                </div>
              </div>
              
              <nav className="flex flex-col gap-0.5">
                {accountLinks.map((item) => (
                  <Link
                    key={item.href}
                    href={withLocale(item.href, locale)}
                    onClick={() => setIsOpen(false)}
                    className="flex items-center gap-3 rounded-2xl px-4 py-3 text-sm font-bold text-slate-600 transition-colors hover:bg-slate-50 hover:text-slate-950"
                  >
                    <item.icon size={18} className="text-slate-400" />
                    {item.label}
                  </Link>
                ))}
              </nav>
              
              <div className="mt-1 border-t border-slate-100 pt-1">
                <button
                  type="button"
                  onClick={handleLogout}
                  className="flex w-full items-center gap-3 rounded-2xl px-4 py-3 text-sm font-bold text-red-500 transition-colors hover:bg-red-50"
                >
                  <LogOut size={18} />
                  {copy.nav.logout}
                </button>
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </div>
  );
}
