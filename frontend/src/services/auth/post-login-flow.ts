import { verifyMSG91Token } from "@/services/api/auth";
import {
  resolveSessionFlow,
  type ExistingSessionResult,
  type NewSessionResult,
  type SessionFlowResult,
} from "@/services/session";
import { setAuthData } from "@/lib/auth-storage";

type VerifiedData = {
  message: string;
};

export type {
  ExistingSessionResult,
  NewSessionResult,
};
export type PostLoginFlowResult = SessionFlowResult;

export const runPostLoginFlow = async (
  verifiedData: VerifiedData,
): Promise<PostLoginFlowResult> => {
  const authResponse = await verifyMSG91Token({
    access_token: verifiedData.message,
  });

  setAuthData(authResponse);

  return resolveSessionFlow();
};
