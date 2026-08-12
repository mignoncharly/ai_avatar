import createNextIntlPlugin from 'next-intl/plugin';

const withNextIntl = createNextIntlPlugin();
const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
const errorTrackingEndpoint = process.env.NEXT_PUBLIC_ERROR_TRACKING_ENDPOINT;
const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL ?? process.env.SUPABASE_URL;
const cspReportOnly = process.env.CSP_REPORT_ONLY !== "false";

function originOf(value) {
  if (!value) return null;
  try {
    return new URL(value).origin;
  } catch {
    return null;
  }
}

const apiOrigin = originOf(apiBaseUrl);
const supabaseOrigin = originOf(supabaseUrl);
const errorTrackingOrigin = originOf(errorTrackingEndpoint);
const cspReportUri = apiOrigin ? `${apiOrigin}/api/v1/security/csp-report` : "/api/v1/security/csp-report";
const connectSources = [
  "'self'",
  apiOrigin,
  supabaseOrigin,
  "https://*.supabase.co",
  "https://api.stripe.com",
  errorTrackingOrigin,
].filter(Boolean);
const mediaSources = ["'self'", "blob:", supabaseOrigin, "https://*.supabase.co"].filter(Boolean);
const csp = [
  "default-src 'self'",
  "base-uri 'self'",
  "object-src 'none'",
  "frame-ancestors 'none'",
  "form-action 'self'",
  "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://js.stripe.com",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "font-src 'self' data:",
  `media-src ${mediaSources.join(" ")}`,
  `connect-src ${connectSources.join(" ")}`,
  "frame-src https://js.stripe.com https://checkout.stripe.com",
  "worker-src 'self' blob:",
  "manifest-src 'self'",
  `report-uri ${cspReportUri}`,
].join("; ");

const baseHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
  { key: cspReportOnly ? "Content-Security-Policy-Report-Only" : "Content-Security-Policy", value: csp },
];
const defaultPermissionsPolicy = { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" };
const capturePermissionsPolicy = { key: "Permissions-Policy", value: "camera=(self), microphone=(self), geolocation=()" };

/** @type {import('next').NextConfig} */
const nextConfig = {
  poweredByHeader: false,
  compress: true,
  async headers() {
    return [
      {
        source: "/:locale/onboarding/:path*",
        headers: [...baseHeaders, capturePermissionsPolicy],
      },
      {
        source: "/:locale/avatar-capture/:path*",
        headers: [...baseHeaders, capturePermissionsPolicy],
      },
      {
        source: "/:locale/dashboard/create-clone/:path*",
        headers: [...baseHeaders, capturePermissionsPolicy],
      },
      {
        source: "/:path*",
        headers: [...baseHeaders, defaultPermissionsPolicy],
      },
    ];
  },
};

export default withNextIntl(nextConfig);
