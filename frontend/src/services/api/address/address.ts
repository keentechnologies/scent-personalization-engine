import { authFetch } from "../client";

export interface AddressItem {
  id: string;
  consignee_name: string;
  phone_number: string;
  secondary_phone_number?: string;
  address_type: string;
  address_line_1: string;
  address_line_2?: string;
  city: string;
  state: string;
  pincode: string;
  is_default: boolean;
}

export interface AddressPayload {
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

export async function fetchAddresses(): Promise<AddressItem[]> {
  const res = await authFetch("/addresses", {
    method: "GET",
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData?.detail || "Failed to fetch addresses.");
  }
  return res.json();
}

export async function addAddress(payload: AddressPayload): Promise<AddressItem> {
  const res = await authFetch("/addresses", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(
      errorData?.detail?.[0]?.msg || errorData?.detail || "Failed to save address."
    );
  }
  return res.json();
}

export async function updateAddress(
  addressId: string,
  payload: AddressPayload
): Promise<AddressItem> {
  const res = await authFetch(`/addresses/${addressId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(
      errorData?.detail?.[0]?.msg || errorData?.detail || "Failed to update address."
    );
  }
  return res.json();
}

export async function deleteAddress(addressId: string): Promise<void> {
  const res = await authFetch(`/addresses/${addressId}`, {
    method: "DELETE",
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData?.detail || "Failed to delete address.");
  }
}
