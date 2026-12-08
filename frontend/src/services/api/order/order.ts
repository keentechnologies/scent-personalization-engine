import { authFetch, publicFetch } from "../client";

export interface CheckoutAddressDetail {
  consignee_name: string;
  phone_number: string;
  secondary_phone_number?: string;
  address_type: string;
  address_line_1: string;
  address_line_2?: string;
  city: string;
  state: string;
  pincode: string;
}

export interface CheckoutItemDetail {
  pre_cart_item_id: string;
  combo_name: string;
  size: string;
  qty: number;
  price: number;
  total_price: number;
  image_url?: string;
  visual_family_id?: string;
}

export interface CheckoutSummaryResponse {
  success: boolean;
  items: CheckoutItemDetail[];
  total_items_price: number;
  delivery_charge: number;
  delivery_discount?: number;
  discount_amount?: number;
  coupon_code?: string;
  coupon_message?: string;
  payable_amount: number;
  address: CheckoutAddressDetail;
}

export interface CreateOrderResponse {
  success: boolean;
  order_id: string;
  payable_amount: number;
  delivery_discount?: number;
  razorpay_order_id: string;
  razorpay_key_id?: string;
  message?: string;
}

export interface OrderItemHistory {
  id: string;
  size: string;
  qty: number;
  price: number;
  combo_name: string;
  description: string;
  accord_1_id: string;
  accord_1_volume_ml: number;
  accord_2_id?: string;
  accord_2_volume_ml?: number;
  accord_3_id?: string;
  accord_3_volume_ml?: number;
}

export interface OrderHistoryItem {
  id: string;
  created_at: string;
  status: string;
  total_amount: number;
  delivery_charge: number;
  delivery_discount?: number;
  payable_amount: number;
  address: CheckoutAddressDetail;
  items: OrderItemHistory[];
}

export async function fetchCheckoutSummary(
  sessionId: string,
  addressId: string,
  couponCode?: string
): Promise<CheckoutSummaryResponse> {
  let path = `/orders/checkout-summary?session_id=${sessionId}&address_id=${addressId}`;
  if (couponCode && couponCode.trim()) {
    path += `&coupon_code=${encodeURIComponent(couponCode.trim())}`;
  }
  const res = await authFetch(path, { method: "GET" });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData?.detail || "Failed to fetch checkout summary.");
  }
  return res.json();
}

export async function createOrder(
  sessionId: string,
  addressId: string,
  couponCode?: string
): Promise<CreateOrderResponse> {
  const res = await authFetch("/orders/create", {
    method: "POST",
    body: JSON.stringify({
      session_id: sessionId,
      address_id: addressId,
      coupon_code: couponCode && couponCode.trim() ? couponCode.trim() : undefined,
    }),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData?.detail || "Failed to create order.");
  }
  return res.json();
}

export async function verifyPayment(
  orderId: string,
  razorpayPaymentId?: string,
  razorpaySignature?: string
): Promise<{ success: boolean; message: string; order_number?: string }> {
  const res = await authFetch("/orders/verify-payment", {
    method: "POST",
    body: JSON.stringify({
      order_id: orderId,
      razorpay_payment_id: razorpayPaymentId,
      razorpay_signature: razorpaySignature,
    }),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData?.detail || "Failed to verify payment.");
  }
  return res.json();
}

export async function fetchOrderHistory(): Promise<OrderHistoryItem[]> {
  const res = await authFetch("/orders/history", {
    method: "GET",
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData?.detail || "Failed to fetch order history.");
  }
  return res.json();
}
