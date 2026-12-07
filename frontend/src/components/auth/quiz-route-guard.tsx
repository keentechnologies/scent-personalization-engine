"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  clearAuthData,
  getJWTToken,
  isTokenExpired,
} from "@/lib/auth-storage";
import { clearSessionId, getSessionId } from "@/services/session";

type QuizRouteGuardProps = {
  children: React.ReactNode;
};

export default function QuizRouteGuard({ children }: QuizRouteGuardProps) {
  const router = useRouter();

  useEffect(() => {
    const token = getJWTToken();
    const sessionId = getSessionId();

    if (!token || isTokenExpired(token) || !sessionId) {
      if (token && isTokenExpired(token)) {
        clearAuthData();
        clearSessionId();
      }
      router.replace("/login");
    }
  }, [router]);

  const token = typeof window !== "undefined" ? getJWTToken() : null;
  const sessionId = typeof window !== "undefined" ? getSessionId() : null;

  if (!token || isTokenExpired(token) || !sessionId) {
    return null;
  }

  return <>{children}</>;
}
