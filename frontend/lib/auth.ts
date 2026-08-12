import type { AuthResponse, UserRead } from "@/types/api";

const USER_KEY = "ai_avatar_pipeline_user";
const AUTH_SESSION_EVENT = "ai-avatar-pipeline-auth-session";
const COOKIE_SESSION_TOKEN = "cookie-session";
const CSRF_COOKIE_NAME = "ai_avatar_csrf";
const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

function notifyAuthSessionChanged(): void {
  window.dispatchEvent(new Event(AUTH_SESSION_EVENT));
}

export function getStoredToken(): string | null {
  if (typeof window === "undefined") {
    return null;
  }

  if (getStoredUser() || readCookie(CSRF_COOKIE_NAME)) {
    return COOKIE_SESSION_TOKEN;
  }
  return null;
}

export function getStoredUser(): UserRead | null {
  if (typeof window === "undefined") {
    return null;
  }

  const rawUser = window.localStorage.getItem(USER_KEY);
  if (!rawUser) {
    return null;
  }

  try {
    return JSON.parse(rawUser) as UserRead;
  } catch {
    clearAuthSession();
    return null;
  }
}

export function storeAuthSession(auth: AuthResponse): void {
  window.localStorage.setItem(USER_KEY, JSON.stringify(auth.user));
  notifyAuthSessionChanged();
}

export function clearAuthSession(): void {
  if (typeof window === "undefined") {
    return;
  }

  window.localStorage.removeItem(USER_KEY);
  notifyAuthSessionChanged();
}

export async function logoutAuthSession(): Promise<void> {
  const csrfToken = readCookie(CSRF_COOKIE_NAME);
  try {
    await fetch(`${API_BASE_URL}/api/v1/auth/logout`, {
      method: "POST",
      credentials: "include",
      headers: csrfToken ? { "X-CSRF-Token": csrfToken } : undefined,
    });
  } finally {
    clearAuthSession();
  }
}

export function subscribeToAuthSession(onStoreChange: () => void): () => void {
  window.addEventListener(AUTH_SESSION_EVENT, onStoreChange);
  window.addEventListener("storage", onStoreChange);

  return () => {
    window.removeEventListener(AUTH_SESSION_EVENT, onStoreChange);
    window.removeEventListener("storage", onStoreChange);
  };
}

export function getAuthSnapshot(): string {
  return JSON.stringify(getStoredUser());
}

export function getAuthServerSnapshot(): string {
  return "null";
}

function readCookie(name: string): string | null {
  const prefix = `${name}=`;
  const value = document.cookie
    .split(";")
    .map((part) => part.trim())
    .find((part) => part.startsWith(prefix));
  return value ? decodeURIComponent(value.slice(prefix.length)) : null;
}
