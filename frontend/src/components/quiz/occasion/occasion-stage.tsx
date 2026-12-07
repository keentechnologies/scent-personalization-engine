"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { occasionOptions } from "@/constants/quiz/occasion-options";
import {
  submitOccasionStage,
  getOccasionStage,
} from "@/services/api/quiz";
import { getSessionId } from "@/services/session";

type OccasionState = Record<string, boolean>;

const initialState: OccasionState =
  occasionOptions.reduce((accumulator, item) => {
    accumulator[item.key] = false;
    return accumulator;
  }, {} as OccasionState);

export default function OccasionStage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [validationError, setValidationError] = useState("");
  const [answers, setAnswers] = useState<OccasionState>(initialState);

  const handleToggle = (key: string) => {
    setAnswers((prev) => ({
      ...prev,
      [key]: !prev[key],
    }));
  };

  const selectedCount = Object.values(answers).filter(Boolean).length;

  const handleSubmit = async () => {
    if (selectedCount < 1) {
      setValidationError("Please select at least one occasion.");
      return;
    }

    try {
      setLoading(true);
      setValidationError("");
      const sessionId = getSessionId();

      if (!sessionId) {
        throw new Error("Session not found");
      }

      const payload = {
        session_id: sessionId,
        ...answers,
      };

      const response = await submitOccasionStage(payload);
      console.log("OCCASION STAGE SUBMITTED", response);
      router.push("/quiz/climate");
    } catch (error) {
      console.log("FAILED TO SUBMIT OCCASION", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const fetchOccasionStage = async () => {
      try {
        const sessionId = getSessionId();
        if (!sessionId) {
          return;
        }

        const response = await getOccasionStage(sessionId);
        console.log("OCCASION RESTORE", response);

        const restoredAnswers: OccasionState = { ...initialState };
        occasionOptions.forEach((item) => {
          restoredAnswers[item.key] = response[item.key];
        });

        setAnswers(restoredAnswers);
      } catch (error) {
        console.log("NO EXISTING OCCASION DATA", error);
      }
    };

    fetchOccasionStage();
  }, []);

  return (
    <div className="flex-1 flex flex-col px-6 py-6 md:py-8 bg-transparent">
      {/* ── Heading ── */}
      <div className="space-y-2">
        <h1 className="heading-serif text-[32px] font-semibold leading-[1.15] tracking-[-0.02em] text-[#f3efe8]">
          Occasion Preferences
        </h1>
        <p className="text-[14px] text-text-secondary leading-relaxed">
          Select the occasions where you would like your fragrance recommendations to perform well.
        </p>
      </div>

      {/* ── Occasions Grid ── */}
      <div className="mt-8 grid grid-cols-2 gap-2.5 sm:gap-3 flex-1 content-start">
        {occasionOptions.map((item) => {
          const isSelected = answers[item.key];
          return (
            <button
              key={item.key}
              type="button"
              onClick={() => handleToggle(item.key)}
              className={`min-h-[52px] h-full w-full rounded-2xl border text-[13px] sm:text-[14px] font-semibold leading-snug transition-all duration-200 cursor-pointer active:scale-[0.97] flex items-center justify-center text-center px-3 py-2.5 ${
                isSelected
                  ? "border-gold bg-[#c4823a] text-[#1a1410] shadow-[0_4px_16px_rgba(196,130,58,0.22)] font-semibold"
                  : "border-border bg-[#1d1a17]/50 text-text-secondary hover:border-gold/60 hover:bg-[#24201d]/60 hover:text-[#f3efe8]"
              }`}
            >
              <span>{item.label}</span>
            </button>
          );
        })}
      </div>

      {/* ── Selection Count and Error Info ── */}
      <div className="mt-6 flex items-center justify-between">
        <p className="text-[13px] font-semibold uppercase tracking-[0.12em] text-text-secondary">
          {selectedCount} Selected{" "}
          <span className={selectedCount >= 1 ? "text-gold font-bold" : "text-text-secondary/70"}>
            (Min 1)
          </span>
        </p>

        {selectedCount >= 1 && (
          <span className="text-[12px] font-semibold text-gold flex items-center gap-1">
            <svg className="w-3.5 h-3.5" viewBox="0 0 20 20" fill="currentColor">
              <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
            </svg>
            Ready
          </span>
        )}
      </div>

      {validationError && (
        <p className="mt-2 text-sm text-error font-medium">
          {validationError}
        </p>
      )}

      {/* ── Continue & Back Buttons ── */}
      <div className="mt-8 pt-4">
        <button
          onClick={handleSubmit}
          disabled={loading}
          className="group btn-gold relative h-[52px] w-full overflow-hidden rounded-2xl text-[15px] font-semibold tracking-wide active:scale-[0.98] disabled:active:scale-100"
        >
          <span className="relative z-10">
            {loading ? "Submitting..." : "Continue"}
          </span>
          <span className="absolute inset-0 z-0 bg-gradient-to-r from-transparent via-white/[0.15] to-transparent -translate-x-full group-hover:translate-x-full transition-transform duration-700" />
        </button>

        <button
          type="button"
          onClick={() => router.push("/quiz/personality")}
          className="btn-outline mt-3 h-[52px] w-full rounded-2xl text-[15px] font-semibold tracking-wide"
        >
          Back
        </button>
      </div>
    </div>
  );
}