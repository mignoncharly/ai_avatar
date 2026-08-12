const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
const COOKIE_SESSION_TOKEN = "cookie-session";
const CSRF_COOKIE_NAME = "ai_avatar_csrf";

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code?: string,
    public readonly requestId?: string | null,
  ) {
    super(message);
  }
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await apiRequest(path, init);
  if (response.status === 401 && path !== "/api/v1/auth/refresh") {
    const refreshed = await refreshBrowserSession();
    if (refreshed) {
      const retry = await apiRequest(path, init);
      return parseApiResponse<T>(retry);
    }
  }

  return parseApiResponse<T>(response);
}

async function apiRequest(path: string, init?: RequestInit): Promise<Response> {
  const headers = new Headers(init?.headers);
  if (!headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (!headers.has("Accept-Language")) {
    headers.set("Accept-Language", readLocaleFromPath());
  }
  const method = (init?.method ?? "GET").toUpperCase();
  if (["POST", "PUT", "PATCH", "DELETE"].includes(method) && !headers.has("X-CSRF-Token")) {
    const csrfToken = readCookie(CSRF_COOKIE_NAME);
    if (csrfToken) {
      headers.set("X-CSRF-Token", csrfToken);
    }
  }

  return fetch(`${API_BASE_URL}${path}`, {
    ...init,
    credentials: "include",
    headers,
  });
}

function readLocaleFromPath(): string {
  if (typeof window === "undefined") {
    return "fr";
  }
  const segment = window.location.pathname.split("/").filter(Boolean)[0];
  return ["fr", "en", "de"].includes(segment) ? segment : "fr";
}

async function parseApiResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = `API request failed with status ${response.status}`;
    let code: string | undefined;
    let requestId: string | null = response.headers.get("X-Request-ID");

    try {
      const payload = (await response.json()) as {
        error?: { code?: string; message?: string; request_id?: string | null };
        detail?: string;
      };
      message = payload.error?.message ?? payload.detail ?? message;
      code = payload.error?.code;
      requestId = payload.error?.request_id ?? requestId;
    } catch {
      // Keep the default message when the response is not JSON.
    }

    throw new ApiError(message, response.status, code, requestId);
  }

  return response.json() as Promise<T>;
}

export function authHeaders(token: string): HeadersInit {
  if (token === COOKIE_SESSION_TOKEN) {
    return {};
  }
  return {
    Authorization: `Bearer ${token}`,
  };
}

async function refreshBrowserSession(): Promise<boolean> {
  try {
    const response = await apiRequest("/api/v1/auth/refresh", { method: "POST" });
    return response.ok;
  } catch {
    return false;
  }
}

function readCookie(name: string): string | null {
  if (typeof document === "undefined") {
    return null;
  }
  const prefix = `${name}=`;
  const value = document.cookie
    .split(";")
    .map((part) => part.trim())
    .find((part) => part.startsWith(prefix));
  return value ? decodeURIComponent(value.slice(prefix.length)) : null;
}
