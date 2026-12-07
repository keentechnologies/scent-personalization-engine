import { authFetch } from "../client";

type OccasionPayload = {
  session_id: string;
  [key: string]: boolean | string;
};

export async function submitOccasionStage(payload: OccasionPayload) {
  const response = await authFetch("/quiz/stages/occasion/submit", {
    method: "POST",
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorData = await response.json();
    console.log("OCCASION API ERROR", errorData);
    throw new Error("Failed to submit occasion stage");
  }

  return response.json();
}

export async function getOccasionStage(sessionId: string) {
  const response = await authFetch(`/quiz/stages/occasion/${sessionId}`, {
    method: "GET",
  });

  if (!response.ok) {
    throw new Error("Failed to fetch occasion stage");
  }

  return response.json();
}
