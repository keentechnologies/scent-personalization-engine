import {
  createSession,
  getCurrentSession,
  type SessionData,
} from "@/services/api/session";
import { setSessionId } from "./session-storage";

export type ExistingSessionResult = {
  type: "existing_session";
  session: {
    id: string;
    current_stage: string;
  };
};

export type NewSessionResult = {
  type: "new_session";
  session: {
    id: string;
  };
};

export type SessionFlowResult = ExistingSessionResult | NewSessionResult;

export function getSessionResumeRoute(currentStage: string): string {
  if (currentStage === "cart") {
    return "/cart";
  }
  return `/quiz/${currentStage}`;
}

export async function startFreshSession(): Promise<SessionData> {
  const newSession = await createSession();
  setSessionId(newSession.id);
  return newSession;
}

export async function resolveSessionFlow(): Promise<SessionFlowResult> {
  try {
    const existingSession = await getCurrentSession();

    if (
      existingSession &&
      existingSession.status === "active" &&
      existingSession.current_stage &&
      existingSession.current_stage !== "completed" &&
      existingSession.current_stage !== "complete"
    ) {
      return {
        type: "existing_session",
        session: {
          id: existingSession.id,
          current_stage: existingSession.current_stage,
        },
      };
    }
  } catch (err) {
    console.log("FAILED TO CHECK CURRENT SESSION, CREATING NEW", err);
  }

  const newSession = await startFreshSession();
  return {
    type: "new_session",
    session: {
      id: newSession.id,
    },
  };
}
