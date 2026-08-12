import { getRequestConfig } from 'next-intl/server';

import { defaultLocale, supportedLocales } from '@/lib/routing';

export default getRequestConfig(async ({ requestLocale }) => {
  const requested = (await requestLocale) ?? defaultLocale;
  const locale = supportedLocales.includes(requested as typeof supportedLocales[number]) ? requested : defaultLocale;
  return {
    locale,
    messages: (await import(`../messages/${locale}.json`)).default
  };
});
