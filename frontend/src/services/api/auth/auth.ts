import { authFetch, publicFetch } from "../client";

type VerifyMSG91Payload = {
  access_token: string;
};

export async function verifyMSG91Token({ access_token }: VerifyMSG91Payload) {
  const response = await publicFetch("/auth/verify-msg91", {
    method: "POST",
    body: JSON.stringify({
      access_token,
    }),
  });

  if (!response.ok) {
    throw new Error("Authentication failed");
  }

  return response.json();
}

export async function getMe() {
  const response = await authFetch("/auth/me", {
    method: "GET",
  });

  if (!response.ok) {
    throw new Error("Failed to fetch user info");
  }

  return response.json();
}
