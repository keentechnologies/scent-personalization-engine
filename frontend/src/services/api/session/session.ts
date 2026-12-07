import { authFetch } from "../client";

export type SessionData = {
  id: string;
  current_stage: string | null;
  status: "active" | "completed" | "abandoned";
  pincode?: string | null;
};

export async function getCurrentSession(): Promise<SessionData | null> {
  const response = await authFetch("/sessions/current", {
    method: "GET",
  });

  if (!response.ok) {
    throw new Error("Failed to fetch session");
  }

  return response.json();
}

export async function createSession(): Promise<SessionData> {
  const response = await authFetch("/sessions/start", {
    method: "POST",
  });

  if (!response.ok) {
    throw new Error("Failed to create session");
  }

  return response.json();
}
