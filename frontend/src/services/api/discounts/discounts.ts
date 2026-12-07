import { optionalAuthFetch, publicFetch } from "../client";

export interface AvailableCoupon {
  code: string;
  description?: string;
  discount_type: "percentage" | "flat" | "bogo";
  discount_value: number;
  max_discount_cap?: number;
  min_order_value: number;
  min_quantity: number;
  is_eligible: boolean;
  shortfall: number;
  condition_message?: string;
  message?: string;
}

export interface ApplyCouponItem {
  size?: "50ml" | "100ml" | string;
  price: number;
  qty: number;
}

export interface ApplyCouponResponse {
  valid: boolean;
  code: string;
  reason: string;
  is_subtle_warning: boolean;
  shortfall: number;
  description?: string;
  discount_type?: string;
  discount_value?: number;
  max_discount_cap?: number;
  discount_amount: number;
  subtotal: number;
  new_subtotal: number;
  message: string;
}

export async function fetchAvailableCoupons(
  cartSubtotal: number = 0,
  totalQty: number = 0
): Promise<AvailableCoupon[]> {
  try {
    const res = await publicFetch(
      `/discounts/available?cart_subtotal=${cartSubtotal}&total_qty=${totalQty}`
    );
    if (!res.ok) {
      return [];
    }
    return res.json();
  } catch {
    return [];
  }
}

export async function applyCouponCode(params: {
  code: string;
  sessionId?: string | null;
  items: ApplyCouponItem[];
}): Promise<ApplyCouponResponse> {
  const res = await optionalAuthFetch("/discounts/apply", {
    method: "POST",
    body: JSON.stringify({
      code: params.code.trim().toUpperCase(),
      session_id: params.sessionId || null,
      items: params.items,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err?.detail || "Unable to apply coupon right now.");
  }
  return res.json();
}
