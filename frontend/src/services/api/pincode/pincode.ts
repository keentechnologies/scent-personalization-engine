import { authFetch } from "../client";

type PincodePayload = {
  pincode: string;
  session_id?: string;
};

export async function checkFreeDelivery(payload: PincodePayload) {
  const response = await authFetch("/check-free-delivery", {
    method: "POST",
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    await response.json().catch(() => null);
    throw new Error("Failed to check free delivery");
  }

  return response.json();
}

export interface PincodeLookupResult {
  pincode: string;
  city: string;
  state: string;
}

export async function lookupPincode(
  pincode: string
): Promise<PincodeLookupResult> {
  const response = await authFetch(`/pincode-lookup/${pincode}`, {
    method: "GET",
  });

  if (!response.ok) {
    throw new Error("Pincode not found");
  }

  return response.json();
}
