"use client";

import { usePathname } from "next/navigation";

import { formatMessage, getDictionary } from "@/lib/i18n";
import { localeFromPathname } from "@/lib/routing";

export function useDictionary() {
  const pathname = usePathname();
  return getDictionary(localeFromPathname(pathname));
}

export { formatMessage };
