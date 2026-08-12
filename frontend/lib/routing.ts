export const defaultLocale = "fr";
export const supportedLocales = [defaultLocale, "en", "de"] as const;
export type SupportedLocale = (typeof supportedLocales)[number];

export function localeFromPathname(pathname: string): SupportedLocale {
  const segment = pathname.split("/").filter(Boolean)[0];
  return supportedLocales.includes(segment as SupportedLocale) ? (segment as SupportedLocale) : defaultLocale;
}

export function withLocale(href: string, locale: string): string {
  if (href === "/") {
    return `/${locale}`;
  }
  return `/${locale}${href.startsWith("/") ? href : `/${href}`}`;
}
