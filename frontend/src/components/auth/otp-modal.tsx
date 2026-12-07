"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  runPostLoginFlow,
  type ExistingSessionResult,
} from "@/services/auth";
import {
  setSessionId,
  startFreshSession,
  getSessionResumeRoute,
} from "@/services/session";
import SessionRecoveryModal from "./session-recovery-modal";

type OTPModalProps = {
  open: boolean;
  onClose: () => void;
};

const OTP_LENGTH = 4;
const RESEND_COOLDOWN_SECONDS = 30;

export default function OTPModal({ open, onClose }: OTPModalProps) {
  const router = useRouter();
  const [digits, setDigits] = useState<string[]>(Array(OTP_LENGTH).fill(""));
  const [loading, setLoading] = useState(false);
  const [resending, setResending] = useState(false);
  const [cooldown, setCooldown] = useState(0);
  const [error, setError] = useState("");
  const [showRecoveryModal, setShowRecoveryModal] = useState(false);
  const [existingSession, setExistingSession] = useState<{
    id: string;
    current_stage: string;
  } | null>(null);

  const inputRefs = useRef<(HTMLInputElement | null)[]>([]);

  // Reset modal state, start resend cooldown, and focus first input when opened
  useEffect(() => {
    if (!open) return;

    const resetTimer = setTimeout(() => {
      setDigits(Array(OTP_LENGTH).fill(""));
      setError("");
      setCooldown(RESEND_COOLDOWN_SECONDS);
    }, 0);
    const focusTimer = setTimeout(() => inputRefs.current[0]?.focus(), 200);

    return () => {
      clearTimeout(resetTimer);
      clearTimeout(focusTimer);
    };
  }, [open]);

  // Cooldown countdown timer for Resend Code
  useEffect(() => {
    if (!open || cooldown <= 0) return;

    const timer = setTimeout(() => {
      setCooldown((prev) => prev - 1);
    }, 1000);

    return () => clearTimeout(timer);
  }, [open, cooldown]);

  const handleVerifySuccess = useCallback(
    async (data: unknown) => {
      try {
        const verifiedData = data as { message: string };
        const result = await runPostLoginFlow(verifiedData);

        if (result.type === "existing_session") {
          const existingSessionResult = result as ExistingSessionResult;
          setExistingSession(existingSessionResult.session);
          setShowRecoveryModal(true);
        }

        if (result.type === "new_session") {
          setSessionId(result.session.id);
          router.push("/quiz/sensitivity");
        }
      } catch (err) {
        console.log("POST LOGIN FLOW FAILED", err);
        setError("Verification failed. Please try again.");
      } finally {
        setLoading(false);
      }
    },
    [router],
  );

  const handleVerifyFailure = useCallback((err: unknown) => {
    console.log("INVALID OTP", err);
    setError("Invalid OTP. Please check and try again.");
    setLoading(false);
    setDigits(Array(OTP_LENGTH).fill(""));
    setTimeout(() => inputRefs.current[0]?.focus(), 100);
  }, []);

  const verifyOtpCode = useCallback(
    (otp: string) => {
      if (otp.length !== OTP_LENGTH || loading) return;

      if (!window.verifyOtp) {
        setError("Verification service unavailable. Please refresh the page.");
        return;
      }

      setLoading(true);
      setError("");
      window.verifyOtp(otp, handleVerifySuccess, handleVerifyFailure);
    },
    [loading, handleVerifySuccess, handleVerifyFailure],
  );

  /* ── Handle individual digit input ── */
  const handleDigitChange = useCallback(
    (index: number, value: string) => {
      if (!/^\d*$/.test(value)) return;

      const newDigits = [...digits];

      if (value.length > 1) {
        // Pasted content — fill from current position
        const pastedDigits = value.slice(0, OTP_LENGTH - index).split("");
        pastedDigits.forEach((d, i) => {
          if (index + i < OTP_LENGTH) newDigits[index + i] = d;
        });
        setDigits(newDigits);
        const nextIndex = Math.min(index + pastedDigits.length, OTP_LENGTH - 1);
        inputRefs.current[nextIndex]?.focus();
      } else {
        newDigits[index] = value;
        setDigits(newDigits);
        if (value && index < OTP_LENGTH - 1) {
          inputRefs.current[index + 1]?.focus();
        }
      }

      if (newDigits.every((d) => d !== "")) {
        verifyOtpCode(newDigits.join(""));
      }
    },
    [digits, verifyOtpCode],
  );

  const handleKeyDown = useCallback(
    (index: number, e: React.KeyboardEvent<HTMLInputElement>) => {
      if (e.key === "Backspace" && !digits[index] && index > 0) {
        inputRefs.current[index - 1]?.focus();
      }
    },
    [digits],
  );

  /* ── Session navigation handlers ── */
  const handleContinueSession = () => {
    if (!existingSession) return;

    setSessionId(existingSession.id);
    router.push(getSessionResumeRoute(existingSession.current_stage));
  };

  const handleStartFreshSession = async () => {
    try {
      await startFreshSession();
      router.push("/quiz/sensitivity");
    } catch (err) {
      console.log("FAILED TO CREATE FRESH SESSION", err);
    }
  };

  const handleVerifyOTP = () => {
    verifyOtpCode(digits.join(""));
  };

  const handleResendOTP = () => {
    if (cooldown > 0 || resending || loading) return;

    if (!window.retryOtp) {
      setError("Unable to resend OTP right now. Please try again.");
      return;
    }

    setResending(true);
    setError("");
    window.retryOtp(
      '11',
      () => {
        setResending(false);
        setDigits(Array(OTP_LENGTH).fill(""));
        setCooldown(RESEND_COOLDOWN_SECONDS);
        inputRefs.current[0]?.focus();
      },
      (err) => {
        console.log("RESEND OTP ERROR", err);
        setResending(false);
        setError("Failed to resend code. Please try again.");
      },
    );
  };

  if (!open) return null;

  const otp = digits.join("");
  const isComplete = otp.length === OTP_LENGTH;

  return (
    <AnimatePresence>
      {open && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="fixed inset-0 z-50 bg-[#0A0A0A]/60 backdrop-blur-md"
            onClick={onClose}
          />

          {/* Modal — bottom sheet on mobile, centered on desktop */}
          <motion.div
            initial={{ y: "100%" }}
            animate={{ y: 0 }}
            exit={{ y: "100%" }}
            transition={{ duration: 0.35, ease: [0.4, 0, 0.2, 1] as const }}
            className="fixed inset-x-0 bottom-0 z-50 mx-auto max-w-md md:inset-0 md:flex md:items-center md:justify-center"
          >
            <div className="rounded-t-[32px] md:rounded-[32px] bg-[#1d1a17]/95 border-t md:border border-border backdrop-blur-xl px-6 md:px-8 pb-[max(1.5rem,env(safe-area-inset-bottom))] md:pb-8 pt-6 shadow-[0_24px_50px_rgba(0,0,0,0.6)] md:w-full md:max-w-sm overflow-hidden relative">
              {/* Visual background ambient glow inside modal */}
              <div className="absolute top-0 right-0 w-[150px] h-[150px] bg-[radial-gradient(circle,rgba(196,130,58,0.12)_0%,transparent_70%)] pointer-events-none" />

              {/* Drag indicator */}
              <div className="mb-5 flex justify-center">
                <div className="h-1 w-10 rounded-full bg-border/40" />
              </div>

              {/* Header */}
              <div>
                <h2 className="heading-serif text-[28px] font-semibold leading-[1.1] tracking-[-0.02em] text-[#f3efe8]">
                  Verify Your Number
                </h2>
                <p className="mt-2 text-[14px] leading-relaxed text-text-secondary">
                  We&rsquo;ve sent a 4-digit code to your mobile number.
                </p>
              </div>

              {/* OTP Digit Boxes */}
              <div className="mt-8 flex justify-between gap-2.5">
                {digits.map((digit, i) => (
                  <input
                    key={i}
                    ref={(el) => { inputRefs.current[i] = el; }}
                    type="text"
                    inputMode="numeric"
                    maxLength={1}
                    value={digit}
                    onChange={(e) => handleDigitChange(i, e.target.value)}
                    onKeyDown={(e) => handleKeyDown(i, e)}
                    onPaste={(e) => {
                      e.preventDefault();
                      const pasted = e.clipboardData
                          .getData("text")
                          .replace(/\D/g, "")
                          .slice(0, OTP_LENGTH);
                      if (pasted) handleDigitChange(0, pasted);
                    }}
                    className={`h-14 w-full rounded-xl border text-center font-serif text-[22px] font-semibold outline-none transition-all duration-200 ${
                      digit
                        ? "border-gold bg-[#24201d]/60 text-[#f3efe8] shadow-sm"
                        : "border-border bg-[#1d1a17]/60 text-text-secondary"
                    } focus:border-gold focus:bg-[#24201d] focus:shadow-[0_0_0_3px_rgba(196,130,58,0.25)]`}
                  />
                ))}
              </div>

              {/* Error message */}
              <AnimatePresence>
                {error && (
                  <motion.p
                    initial={{ opacity: 0, y: -6 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -6 }}
                    className="mt-3 text-[13px] font-medium text-error"
                  >
                    {error}
                  </motion.p>
                )}
              </AnimatePresence>

              {/* Verify button */}
              <button
                type="button"
                onClick={handleVerifyOTP}
                disabled={loading || !isComplete}
                className="group btn-gold relative mt-6 h-14 w-full overflow-hidden rounded-2xl text-[15px] font-semibold tracking-wide active:scale-[0.98] disabled:active:scale-100"
              >
                <span className="relative z-10">
                  {loading ? (
                    <span className="flex items-center justify-center gap-2">
                      <span className="h-4 w-4 animate-spin rounded-full border-2 border-[#1a1410]/30 border-t-[#1a1410]" />
                      Verifying...
                    </span>
                  ) : (
                    "Verify & Continue →"
                  )}
                </span>
                <span className="absolute inset-0 z-0 bg-gradient-to-r from-transparent via-white/[0.15] to-transparent translate-x-[-100%] group-hover:translate-x-[100%] transition-transform duration-700" />
              </button>

              {/* Close / resend */}
              <div className="mt-5 flex items-center justify-between">
                <button
                  type="button"
                  onClick={onClose}
                  className="text-[13px] font-medium text-text-secondary hover:text-[#f3efe8] transition-colors cursor-pointer"
                >
                  ← Change Number
                </button>
                <button
                  type="button"
                  onClick={handleResendOTP}
                  disabled={cooldown > 0 || resending || loading}
                  className="text-[13px] font-medium text-gold hover:text-[#d18d43] disabled:text-text-secondary/50 disabled:cursor-not-allowed transition-colors cursor-pointer"
                >
                  {resending
                    ? "Resending..."
                    : cooldown > 0
                      ? `Resend in ${cooldown}s`
                      : "Resend Code"}
                </button>
              </div>
            </div>
          </motion.div>

          <SessionRecoveryModal
            open={showRecoveryModal}
            currentStage={existingSession?.current_stage || ""}
            onContinue={handleContinueSession}
            onStartFresh={handleStartFreshSession}
          />
        </>
      )}
    </AnimatePresence>
  );
}
