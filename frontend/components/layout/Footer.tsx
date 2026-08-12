"use client";

import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";
import { 
  Globe, 
  Briefcase, 
  CodeXml, 
  Mail,
  ShieldCheck
} from "lucide-react";
import { useDictionary } from "@/lib/i18n-client";
import { localeFromPathname, withLocale } from "@/lib/routing";

export function Footer() {
  const pathname = usePathname();
  const locale = localeFromPathname(pathname);
  const copy = useDictionary();

  const footerLinks = {
    product: [
      { label: copy.common.dashboard, href: "/dashboard" },
      { label: copy.common.createClone, href: "/dashboard/create-clone" },
      { label: copy.common.pricing, href: "/#pricing" },
      { label: copy.common.faq, href: "/#faq" },
    ],
    legal: [
      { label: copy.footer.terms, href: "/terms" },
      { label: copy.footer.privacy, href: "/privacy" },
      { label: copy.footer.refund, href: "/refund" },
      { label: copy.footer.cookies, href: "/cookies" },
    ],
  };

  const socialLinks = [
    { icon: Globe, href: "https://twitter.com/itsme_ai", label: "Twitter" },
    { icon: Briefcase, href: "https://linkedin.com/company/itsme", label: "LinkedIn" },
    { icon: CodeXml, href: "https://github.com/itsme-ai", label: "GitHub" },
  ];

  return (
    <footer className="border-t border-slate-100 bg-white pt-20 pb-10">
      <div className="mx-auto max-w-7xl px-6 md:px-8">
        <div className="grid gap-12 lg:grid-cols-4 lg:gap-8">
          {/* Brand Info */}
          <div className="flex flex-col items-start gap-6">
            <Link href={withLocale("/", locale)} className="group flex items-center gap-3">
              <div className="relative h-10 w-10 overflow-hidden rounded-xl bg-slate-950 shadow-md shadow-slate-200 transition-transform group-hover:scale-105">
                <Image 
                  src="/logo.png" 
                  alt="ItsMe" 
                  fill
                  sizes="40px"
                  className="object-cover"
                />
              </div>
              <span className="text-xl font-black tracking-tight text-slate-950">
                Its<span className="text-teal-600">Me</span>
              </span>
            </Link>
            <p className="text-sm leading-relaxed text-slate-500">
              {copy.footer.text}
            </p>
            <div className="flex items-center gap-4">
              {socialLinks.map((social) => (
                <a
                  key={social.label}
                  href={social.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex h-10 w-10 items-center justify-center rounded-full bg-slate-50 text-slate-400 transition-all hover:bg-slate-950 hover:text-white"
                >
                  <social.icon size={18} />
                </a>
              ))}
            </div>
          </div>

          {/* Links Sections */}
          <div className="grid grid-cols-2 gap-8 sm:grid-cols-3 lg:col-span-3">
            <div>
              <h4 className="text-xs font-black uppercase tracking-[0.2em] text-slate-400">{copy.footer.product}</h4>
              <ul className="mt-6 space-y-4">
                {footerLinks.product.map((link) => (
                  <li key={link.label}>
                    <Link href={withLocale(link.href, locale)} className="text-sm font-bold text-slate-600 hover:text-teal-600">
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <h4 className="text-xs font-black uppercase tracking-[0.2em] text-slate-400">{copy.footer.legal}</h4>
              <ul className="mt-6 space-y-4">
                {footerLinks.legal.map((link) => (
                  <li key={link.label}>
                    <Link href={withLocale(link.href, locale)} className="text-sm font-bold text-slate-600 hover:text-teal-600">
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
            <div className="col-span-2 sm:col-span-1">
              <h4 className="text-xs font-black uppercase tracking-[0.2em] text-slate-400">{copy.footer.support}</h4>
              <div className="mt-6 flex flex-col gap-4">
                <a 
                  href={`mailto:${copy.common.supportEmail}`} 
                  className="flex items-center gap-3 rounded-2xl bg-slate-50 p-4 transition-colors hover:bg-slate-100"
                >
                  <div className="flex h-10 w-10 items-center justify-center rounded-full bg-white text-teal-600 shadow-sm">
                    <Mail size={18} />
                  </div>
                  <div>
                    <p className="text-xs font-black text-slate-400">{copy.footer.emailUs}</p>
                    <p className="text-sm font-bold text-slate-900">{copy.common.supportEmail}</p>
                  </div>
                </a>
                <div className="flex items-center gap-2 rounded-full border border-teal-100 bg-teal-50 px-4 py-2 text-[10px] font-black uppercase tracking-widest text-teal-700">
                  <ShieldCheck size={12} />
                  {copy.footer.secure}
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="mt-20 flex flex-col items-center justify-between gap-6 border-t border-slate-100 pt-10 md:flex-row">
          <p className="text-xs font-bold text-slate-400">
            © {new Date().getFullYear()} ItsMe AI. {copy.footer.rights}
          </p>
          <div className="flex items-center gap-6">
            <span className="flex items-center gap-2 text-[10px] font-black uppercase tracking-widest text-slate-400">
              <span className="h-2 w-2 rounded-full bg-green-500 animate-pulse" />
              {copy.footer.operational}
            </span>
          </div>
        </div>
      </div>
    </footer>
  );
}
