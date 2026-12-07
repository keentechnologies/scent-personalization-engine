"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  submitPerceptionStage,
  getPerceptionStage,
} from "@/services/api/quiz";
import { getSessionId } from "@/services/session";
import { perceptionDescriptors as descriptors } from "@/constants/quiz";

type PerceptionState = {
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

const initialState: PerceptionState = {
  p_1: false,
  p_2: false,
  p_3: false,
  p_4: false,
  p_5: false,
  p_6: false,
  p_7: false,
  p_8: false,
  p_9: false,
  p_10: false,
  p_11: false,
  p_12: false,
  p_13: false,
  p_14: false,
  p_15: false,
  p_16: false,
  p_17: false,
  p_18: false,
  p_19: false,
  p_20: false,
  p_21: false,
  p_22: false,
};

export default function PerceptionStage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [validationError, setValidationError] = useState("");
  const [answers, setAnswers] = useState<PerceptionState>(initialState);

  const handleToggle = (key: keyof PerceptionState) => {
    setAnswers((prev) => ({
      ...prev,
      [key]: !prev[key],
    }));
  };

  const selectedCount = Object.values(answers).filter(Boolean).length;

  const handleSubmit = async () => {
    if (selectedCount < 5) {
      setValidationError("Please select at least 5 descriptors.");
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

      const response = await submitPerceptionStage(payload);
      console.log("PERCEPTION STAGE SUBMITTED", response);
      router.push("/quiz/personality");
    } catch (error) {
      console.log("FAILED TO SUBMIT PERCEPTION", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const fetchPerceptionStage = async () => {
      try {
        const sessionId = getSessionId();
        if (!sessionId) {
          return;
        }

        const response = await getPerceptionStage(sessionId);
        console.log("PERCEPTION RESTORE", response);

        setAnswers({
          p_1: response.p_1,
          p_2: response.p_2,
          p_3: response.p_3,
          p_4: response.p_4,
          p_5: response.p_5,
          p_6: response.p_6,
          p_7: response.p_7,
          p_8: response.p_8,
          p_9: response.p_9,
          p_10: response.p_10,
          p_11: response.p_11,
          p_12: response.p_12,
          p_13: response.p_13,
          p_14: response.p_14,
          p_15: response.p_15,
          p_16: response.p_16,
          p_17: response.p_17,
          p_18: response.p_18,
          p_19: response.p_19,
          p_20: response.p_20,
          p_21: response.p_21,
          p_22: response.p_22,
        });
      } catch (error) {
        console.log("NO EXISTING PERCEPTION DATA", error);
      }
    };

    fetchPerceptionStage();
  }, []);

  return (
    <div className="flex-1 flex flex-col px-6 py-6 md:py-8 bg-transparent">
      {/* ── Heading ── */}
      <div className="space-y-2">
        <h1 className="heading-serif text-[32px] font-semibold leading-[1.15] tracking-[-0.02em] text-[#f3efe8]">
          Perception
        </h1>
        <p className="text-[14px] text-text-secondary leading-relaxed">
          Select at least 5 descriptors that best match how you want your fragrance to feel.
        </p>
      </div>

      {/* ── Descriptors Grid ── */}
      <div className="mt-8 grid grid-cols-2 gap-2.5 sm:gap-3 flex-1 content-start">
        {descriptors.map((item) => {
          const isSelected = answers[item.key as keyof PerceptionState];
          return (
            <button
              key={item.key}
              type="button"
              onClick={() => handleToggle(item.key as keyof PerceptionState)}
              className={`h-[50px] w-full rounded-2xl border text-[14px] font-semibold transition-all duration-200 cursor-pointer active:scale-[0.97] flex items-center justify-center text-center px-3 ${
                isSelected
                  ? "border-gold bg-[#c4823a] text-[#1a1410] shadow-[0_4px_16px_rgba(196,130,58,0.22)] font-semibold"
                  : "border-border bg-[#1d1a17]/50 text-text-secondary hover:border-gold/60 hover:bg-[#24201d]/60 hover:text-[#f3efe8]"
              }`}
            >
              <span className="truncate">{item.label}</span>
            </button>
          );
        })}
      </div>

      {/* ── Selection Count and Error Info ── */}
      <div className="mt-6 flex items-center justify-between">
        <p className="text-[13px] font-semibold uppercase tracking-[0.12em] text-text-secondary">
          {selectedCount} Selected{" "}
          <span className={selectedCount >= 5 ? "text-gold font-bold" : "text-text-secondary/70"}>
            (Min 5)
          </span>
        </p>

        {selectedCount >= 5 && (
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
          onClick={() => router.push("/quiz/gender")}
          className="btn-outline mt-3 h-[52px] w-full rounded-2xl text-[15px] font-semibold tracking-wide"
        >
          Back
        </button>
      </div>
    </div>
  );
}