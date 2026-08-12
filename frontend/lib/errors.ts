import { ApiError } from "@/lib/api";
import { clearAuthSession } from "@/lib/auth";
import { currentBrowserLocale, getDictionary } from "@/lib/i18n";

export function userFacingError(error: unknown): string {
  const copy = getDictionary(currentBrowserLocale());
  if (!(error instanceof ApiError)) {
    return error instanceof Error ? error.message : copy.errors.generic;
  }

  const suffix = error.requestId ? ` Request ID: ${error.requestId}` : "";
  if (error.status === 401) {
    return `${copy.errors.unauthorized}${suffix}`;
  }
  if (error.status === 403) {
    return `${copy.errors.forbidden}${suffix}`;
  }
  if (error.status === 409) {
    return `${error.message}${suffix}`;
  }
  if (error.status === 422) {
    return `${copy.errors.invalidValues}${suffix}`;
  }
  if (error.status === 429) {
    return `${copy.errors.rateLimited}${suffix}`;
  }
  return `${error.message}${suffix}`;
}

export function clearAuthForUnauthorized(error: unknown): boolean {
  if (error instanceof ApiError && error.status === 401) {
    clearAuthSession();
    return true;
  }
  return false;
}
