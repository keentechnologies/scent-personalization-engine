import { authFetch } from "../client";

export { API_BASE_URL } from "../client";

type SensitivityPayload = {
  session_id: string;
  has_migraine_issues: boolean;
  has_respiratory_issues: boolean;
  has_skin_sensitivity: boolean;
  has_strong_smell_discomfort: boolean;
  has_body_odour_concern: boolean;
};

export async function submitSensitivityStage(payload: SensitivityPayload) {
  const response = await authFetch("/quiz/stages/sensitivity/submit", {
    method: "POST",
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorData = await response.json();
    console.log("SENSITIVITY API ERROR", errorData);
    throw new Error("Failed to submit sensitivity stage");
  }

  return response.json();
}

export async function getSensitivityStage(sessionId: string) {
  const response = await authFetch(`/quiz/stages/sensitivity/${sessionId}`, {
    method: "GET",
  });

  if (!response.ok) {
    throw new Error("Failed to fetch sensitivity stage");
  }

  return response.json();
}
