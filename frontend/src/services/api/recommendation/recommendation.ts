import { authFetch } from "../client";

type RecommendationPayload = {
  session_id: string;
  pincode: string;
};

export async function generateRecommendations(payload: RecommendationPayload) {
  const response = await authFetch("/recommendation/generate", {
    method: "POST",
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorData = await response.json();
    console.log("RECOMMENDATION API ERROR", errorData);
    throw new Error("Failed to generate recommendation");
  }

  return response.json();
}
