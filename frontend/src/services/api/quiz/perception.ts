import { authFetch } from "../client";

type PerceptionPayload = {
  session_id: string;
  p_1: boolean;
  p_2: boolean;
  p_3: boolean;
  p_4: boolean;
  p_5: boolean;
  p_6: boolean;
  p_7: boolean;
  p_8: boolean;
  p_9: boolean;
  p_10: boolean;
  p_11: boolean;
  p_12: boolean;
  p_13: boolean;
  p_14: boolean;
  p_15: boolean;
  p_16: boolean;
  p_17: boolean;
  p_18: boolean;
  p_19: boolean;
  p_20: boolean;
  p_21: boolean;
  p_22: boolean;
};

export async function submitPerceptionStage(payload: PerceptionPayload) {
  const response = await authFetch("/quiz/stages/perception/submit", {
    method: "POST",
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorData = await response.json();
    console.log("PERCEPTION API ERROR", errorData);
    throw new Error("Failed to submit perception stage");
  }

  return response.json();
}

export async function getPerceptionStage(sessionId: string) {
  const response = await authFetch(`/quiz/stages/perception/${sessionId}`, {
    method: "GET",
  });

  if (!response.ok) {
    throw new Error("Failed to fetch perception stage");
  }

  return response.json();
}
