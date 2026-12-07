import { API_BASE_URL } from "./client";

export interface PromoUser {
  id: string;
  name?: string | null;
  email?: string | null;
  phone_number?: string | null;
  roles: string[];
  is_active?: boolean;
}

export interface PromoLoginResponse {
  access_token: string;
  token_type: string;
  user: PromoUser;
}

export async function loginPromotionsPortal(
  identifier: string,
  password: string
): Promise<PromoLoginResponse> {
  const res = await fetch(`${API_BASE_URL}/api/promotions/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ identifier: identifier.trim(), password }),
  });

  if (!res.ok) {
    const errData = await res.json().catch(() => ({}));
    throw new Error(errData?.detail || "Invalid email/mobile or password.");
  }

  return res.json();
}
