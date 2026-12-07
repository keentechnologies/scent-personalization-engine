import { authFetch } from "../client";

type GenderPayload = {
  session_id: string;
  masculine_score: number;
  feminine_score: number;
  unisex_score: number;
};

export async function submitGenderStage(payload: GenderPayload) {
  const response = await authFetch("/quiz/stages/gender/submit", {
    method: "POST",
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorData = await response.json();
    console.log("GENDER API ERROR", errorData);
    throw new Error("Failed to submit gender stage");
  }

  return response.json();
}

export async function getGenderStage(sessionId: string) {
  const response = await authFetch(`/quiz/stages/gender/${sessionId}`, {
    method: "GET",
  });

  if (!response.ok) {
    throw new Error("Failed to fetch gender stage");
  }

  return response.json();
}
