import {
  clearAuthData,
  getJWTToken,
  hasValidJWTToken,
  isTokenExpired,
} from "@/lib/auth-storage";
import { clearSessionId } from "@/services/session/session-storage";

export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
).replace(/\/+$/, "");

export function resolveApiAssetUrl(
  path?: string | null,
  fallback = "/assets/pricing-bottle.png",
): string {
  if (!path) return fallback;
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${API_BASE_URL}${path.startsWith("/") ? "" : "/"}${path}`;
}

export class AuthExpiredError extends Error {
  constructor(message = "Session expired. Redirecting to login...") {
    super(message);
    this.name = "AuthExpiredError";
  }
}

function handleSessionExpired(): never {
  clearAuthData();
  clearSessionId();

  if (typeof window !== "undefined" && window.location.pathname !== "/login") {
    window.location.replace("/login");
  }

  throw new AuthExpiredError();
}

export async function publicFetch(
  path: string,
  options: RequestInit = {},
): Promise<Response> {
  const headers = new Headers(options.headers);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  return fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });
}

export async function optionalAuthFetch(
  path: string,
  options: RequestInit = {},
): Promise<Response> {
  const headers = new Headers(options.headers);
  if (hasValidJWTToken()) {
    const token = getJWTToken();
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
  }
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  return fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });
}

export async function authFetch(
  path: string,
  options: RequestInit = {},
): Promise<Response> {
  const token = getJWTToken();

  // Pre-flight check: avoid sending requests with missing or expired JWTs
  if (!token || isTokenExpired(token)) {
    handleSessionExpired();
  }

  const headers = new Headers(options.headers);
  headers.set("Authorization", `Bearer ${token}`);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  // Post-flight safety net: redirect if backend rejects token with 401
  if (response.status === 401) {
    handleSessionExpired();
  }

  return response;
}
