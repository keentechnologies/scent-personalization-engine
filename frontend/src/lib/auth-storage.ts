export function setAuthData(data: {
  jwt_token: string;
  user_id: string;
  phone_number: string;
}) {
  localStorage.setItem("jwt_token", data.jwt_token);
  localStorage.setItem("user_id", data.user_id);
  localStorage.setItem("phone_number", data.phone_number);
}

export function getJWTToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("jwt_token");
}

export function isTokenExpired(token: string | null): boolean {
  if (!token) return true;

  try {
    const parts = token.split(".");
    if (parts.length !== 3) return true;

    const base64 = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const padded = base64.padEnd(
      base64.length + ((4 - (base64.length % 4)) % 4),
      "=",
    );
    const payload = JSON.parse(atob(padded)) as { exp?: number };

    if (typeof payload.exp !== "number") return true;
    return Date.now() >= payload.exp * 1000;
  } catch {
    return true;
  }
}

export function hasValidJWTToken(): boolean {
  return !isTokenExpired(getJWTToken());
}

export function clearAuthData() {
  if (typeof window === "undefined") return;
  localStorage.removeItem("jwt_token");
  localStorage.removeItem("user_id");
  localStorage.removeItem("phone_number");
}
