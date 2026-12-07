import { authFetch } from "../client";

type PersonalityPayload = {
  session_id: string;
  pr_1: number;
  pr_2: number;
  pr_3: number;
  pr_4: number;
  pr_5: number;
};

export async function submitPersonalityStage(payload: PersonalityPayload) {
  const response = await authFetch("/quiz/stages/personality/submit", {
    method: "POST",
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorData = await response.json();
    console.log("PERSONALITY API ERROR", errorData);
    throw new Error("Failed to submit personality stage");
  }

  return response.json();
}

export async function getPersonalityStage(sessionId: string) {
  const response = await authFetch(`/quiz/stages/personality/${sessionId}`, {
    method: "GET",
  });

  if (!response.ok) {
    throw new Error("Failed to fetch personality stage");
  }

  return response.json();
}
