import { API_BASE_URL } from "./client";

export interface Coupon {
  id: string;
  code: string;
  description?: string;
  coupon_type: "generic" | "influencer";
  discount_type: "percentage" | "flat" | "bogo";
  discount_value: number;
  max_discount_cap?: number;
  min_order_value: number;
  min_quantity: number;
  influencer_id?: string;
  influencer_name?: string;
  commission_type?: "flat" | "percentage";
  commission_value?: number;
  total_usage_limit?: number;
  per_user_limit: number;
  usage_count: number;
  start_date?: string;
  expiry_date?: string;
  is_active: boolean;
  is_deleted?: boolean;
  created_at: string;
}

export interface Influencer {
  id: string;
  name: string;
  phone: string;
  email?: string;
  is_verified?: boolean;
  is_active: boolean;
  is_deleted?: boolean;
  total_orders_driven: number;
  total_revenue_driven: number;
  total_commission_earned: number;
  assigned_coupons: string[];
  created_at: string;
}

export class OpsApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.name = "OpsApiError";
    this.status = status;
  }
}

async function opsRequest<T>(
  path: string,
  token: string,
  options: RequestInit = {},
  fallbackError = "Request failed."
): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("Authorization", `Bearer ${token}`);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let detail = fallbackError;
    try {
      const errData = await res.json();
      detail = errData?.detail || errData?.message || fallbackError;
    } catch {}
    throw new OpsApiError(res.status, detail);
  }

  return res.json();
}

export function fetchOpsCoupons(token: string, includeArchived = false): Promise<Coupon[]> {
  const qs = includeArchived ? "?include_deleted=true" : "";
  return opsRequest<Coupon[]>(`/api/promotions/discounts/coupons${qs}`, token, {}, "Failed to load coupons.");
}

export function createOpsCoupon(token: string, payload: Record<string, unknown>): Promise<Coupon> {
  return opsRequest<Coupon>(
    "/api/promotions/discounts/coupons",
    token,
    { method: "POST", body: JSON.stringify(payload) },
    "Failed to create coupon."
  );
}

export function updateOpsCoupon(
  token: string,
  couponId: string,
  payload: Record<string, unknown>
): Promise<Coupon> {
  return opsRequest<Coupon>(
    `/api/promotions/discounts/coupons/${couponId}`,
    token,
    { method: "PUT", body: JSON.stringify(payload) },
    "Failed to update coupon."
  );
}

export function toggleOpsCoupon(token: string, couponId: string): Promise<Coupon> {
  return opsRequest<Coupon>(
    `/api/promotions/discounts/coupons/${couponId}/toggle`,
    token,
    { method: "PATCH" },
    "Failed to toggle coupon."
  );
}

export function archiveOpsCoupon(token: string, couponId: string): Promise<{ success: boolean; message: string }> {
  return opsRequest(
    `/api/promotions/discounts/coupons/${couponId}`,
    token,
    { method: "DELETE" },
    "Failed to archive coupon."
  );
}

export function restoreOpsCoupon(token: string, couponId: string): Promise<Coupon> {
  return opsRequest<Coupon>(
    `/api/promotions/discounts/coupons/${couponId}/restore`,
    token,
    { method: "PATCH" },
    "Failed to restore coupon."
  );
}

export function fetchOpsInfluencers(token: string): Promise<Influencer[]> {
  return opsRequest<Influencer[]>("/api/promotions/discounts/influencers", token, {}, "Failed to load influencers.");
}

export function createOpsInfluencer(
  token: string,
  payload: Record<string, unknown>
): Promise<Influencer> {
  return opsRequest<Influencer>(
    "/api/promotions/discounts/influencers",
    token,
    { method: "POST", body: JSON.stringify(payload) },
    "Failed to register influencer."
  );
}

export function updateOpsInfluencer(
  token: string,
  influencerId: string,
  payload: Record<string, unknown>
): Promise<Influencer> {
  return opsRequest<Influencer>(
    `/api/promotions/discounts/influencers/${influencerId}`,
    token,
    { method: "PUT", body: JSON.stringify(payload) },
    "Failed to update influencer."
  );
}

export function toggleOpsInfluencer(token: string, influencerId: string): Promise<Influencer> {
  return opsRequest<Influencer>(
    `/api/promotions/discounts/influencers/${influencerId}/toggle`,
    token,
    { method: "PATCH" },
    "Failed to update influencer status."
  );
}

export function deleteOpsInfluencer(
  token: string,
  influencerId: string
): Promise<{ success: boolean; message: string }> {
  return opsRequest(
    `/api/promotions/discounts/influencers/${influencerId}`,
    token,
    { method: "DELETE" },
    "Failed to delete influencer."
  );
}
