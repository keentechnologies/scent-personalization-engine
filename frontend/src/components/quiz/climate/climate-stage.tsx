"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { checkFreeDelivery } from "@/services/api/pincode";
import ProcessingModal from "@/components/modals/processing-modal";
import { generateRecommendations } from "@/services/api/recommendation";
import { getSessionId } from "@/services/session";

const processingMessages = [
  "Analyzing your fragrance profile...",
  "Understanding your scent personality...",
  "Matching environmental compatibility...",
  "Building your personalized recommendations...",
];

export default function ClimateStage() {
  const router = useRouter();
  const [pincode, setPincode] = useState("");
  const [loading, setLoading] = useState(false);
  const [checked, setChecked] = useState(false);
  const [freeDelivery, setFreeDelivery] = useState(false);
  const [showDeliveryModal, setShowDeliveryModal] = useState(false);
  const [showInvalidPincodeModal, setShowInvalidPincodeModal] = useState(false);
  const [invalidPincodeMessage, setInvalidPincodeMessage] = useState("");
  const [error, setError] = useState("");
  const [processing, setProcessing] = useState(false);
  const [messageIndex, setMessageIndex] = useState(0);

  const handleCheckAvailability = async () => {
    try {
      setLoading(true);
      setError("");
      setChecked(false);

      if (pincode.length !== 6) {
        setError("Please enter a valid 6-digit pincode.");
        return;
      }

      const sessionId = getSessionId();
      const response = await checkFreeDelivery({
        pincode,
        session_id: sessionId || undefined,
      });

      if (!response.valid_pincode || !response.success) {
        setFreeDelivery(false);
        setChecked(false);
        setInvalidPincodeMessage(
          response.message ||
            "Your entered pincode is not valid. Please enter a correct pincode."
        );
        setShowInvalidPincodeModal(true);
        return;
      }

      setFreeDelivery(Boolean(response.free_delivery));
      setChecked(true);
      setShowDeliveryModal(true);
    } catch {
      setError("Unable to check delivery availability. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!processing) {
      return;
    }

    const interval = setInterval(() => {
      setMessageIndex((prev) => (prev + 1) % processingMessages.length);
    }, 2200);

    return () => clearInterval(interval);
  }, [processing]);

  const handleGenerateRecommendations = async () => {
    try {
      setProcessing(true);
      setError("");
      const sessionId = getSessionId();

      if (!sessionId) {
        throw new Error("Session not found");
      }

      await generateRecommendations({
        session_id: sessionId,
        pincode,
      });

      router.push("/cart");
    } catch {
      setError("Failed to generate recommendations. Please try again.");
      setProcessing(false);
    }
  };

  const handleProceedFromModal = async () => {
    setShowDeliveryModal(false);
    await handleGenerateRecommendations();
  };

  const handleMainAction = async () => {
    if (checked) {
      await handleGenerateRecommendations();
    } else {
      await handleCheckAvailability();
    }
  };

  return (
    <>
      <ProcessingModal
        isOpen={processing}
        message={processingMessages[messageIndex]}
      />

      <AnimatePresence>
        {showDeliveryModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center px-5">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setShowDeliveryModal(false)}
              className="absolute inset-0 bg-black/60 backdrop-blur-md"
            />

            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 15 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 15 }}
              transition={{ type: "spring", duration: 0.4 }}
              className="relative w-full max-w-sm rounded-[32px] bg-[#1d1a17]/95 border border-border p-6 shadow-[0_24px_50px_rgba(0,0,0,0.6)] text-center space-y-5 overflow-hidden"
            >
              <div className="absolute top-0 right-0 w-[150px] h-[150px] bg-[radial-gradient(circle,rgba(196,130,58,0.12)_0%,transparent_70%)] pointer-events-none" />

              {freeDelivery ? (
                <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-[#c4823a]/15 text-gold border border-gold/20 relative z-10">
                  <svg className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
                  </svg>
                </div>
              ) : (
                <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-[#c4823a]/15 text-gold border border-gold/20 relative z-10">
                  <span className="text-xl font-bold font-serif tracking-tight">₹100</span>
                </div>
              )}

              <div className="space-y-2 relative z-10">
                <h2 className="heading-serif text-2xl font-bold text-[#f3efe8] tracking-tight">
                  {freeDelivery ? "Complimentary Shipping" : "₹100 Off Your Delivery!"}
                </h2>
                <p className="text-[14px] text-text-secondary leading-relaxed">
                  {freeDelivery
                    ? "Congratulations! Your location qualifies for free delivery. We will ship your personalized fragrance at no extra cost."
                    : "Great news! Since shipping to your location is over ₹100, we have applied a flat discount of ₹100 off on your delivery charges."}
                </p>
              </div>

              <button
                type="button"
                onClick={handleProceedFromModal}
                disabled={processing}
                className="btn-gold h-[52px] w-full rounded-2xl text-[15px] font-semibold tracking-wide relative z-10"
              >
                {processing ? "Generating..." : "Proceed"}
              </button>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {showInvalidPincodeModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center px-5">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setShowInvalidPincodeModal(false)}
              className="absolute inset-0 bg-black/60 backdrop-blur-md"
            />

            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 15 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 15 }}
              transition={{ type: "spring", duration: 0.4 }}
              className="relative w-full max-w-sm rounded-[32px] bg-[#1d1a17]/95 border border-border p-6 shadow-[0_24px_50px_rgba(0,0,0,0.6)] text-center space-y-5 overflow-hidden"
            >
              <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-error/15 text-error border border-error/30 relative z-10">
                <svg className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
                </svg>
              </div>

              <div className="space-y-2 relative z-10">
                <h2 className="heading-serif text-2xl font-bold text-[#f3efe8] tracking-tight">
                  Invalid Pincode
                </h2>
                <p className="text-[14px] text-text-secondary leading-relaxed">
                  {invalidPincodeMessage ||
                    "Your entered pincode is not valid. Please enter a correct pincode."}
                </p>
              </div>

              <button
                type="button"
                onClick={() => setShowInvalidPincodeModal(false)}
                className="btn-gold h-[52px] w-full rounded-2xl text-[15px] font-semibold tracking-wide relative z-10"
              >
                Enter Correct Pincode
              </button>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      <div className="flex-1 flex flex-col px-6 py-6 md:py-8 bg-transparent">
        <div className="space-y-2">
          <h1 className="heading-serif text-[32px] font-semibold leading-[1.15] tracking-[-0.02em] text-[#f3efe8]">
            Delivery Availability
          </h1>
          <p className="text-[14px] text-text-secondary leading-relaxed">
            Please enter your pincode to check eligibility for free delivery.
          </p>
        </div>

        <div className="mt-8 space-y-4 flex-1">
          <input
            type="text"
            inputMode="numeric"
            value={pincode}
            onChange={(event) => {
              const val = event.target.value.replace(/\D/g, "");
              setPincode(val);
              setChecked(false);
              setError("");
            }}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                event.preventDefault();
                handleMainAction();
              }
            }}
            placeholder="Enter 6-digit pincode"
            maxLength={6}
            className="h-[52px] w-full rounded-2xl border border-border bg-[#1d1a17]/60 backdrop-blur-md px-4 outline-none text-[16px] font-semibold text-[#f3efe8] transition-all duration-300 focus:border-gold focus:shadow-[0_0_0_4px_rgba(196,130,58,0.15)] placeholder:text-[#b8aea1]/30"
          />

          {checked && (
            <div className="rounded-2xl border border-border bg-[#24201d]/60 backdrop-blur-md p-4 shadow-sm">
              <p className="text-[14px] font-semibold text-gold">
                {freeDelivery
                  ? "✓ Free delivery available for your location"
                  : "✓ Flat ₹100 discount applied to delivery charges"}
              </p>
            </div>
          )}

          {error && <p className="text-sm text-error font-medium">{error}</p>}
        </div>

        <div className="mt-8 pt-4">
          <button
            onClick={handleMainAction}
            disabled={loading || processing}
            className="group btn-gold relative h-[52px] w-full overflow-hidden rounded-2xl text-[15px] font-semibold tracking-wide active:scale-[0.98] disabled:active:scale-100"
          >
            <span className="relative z-10">
              {loading
                ? "Checking availability..."
                : processing
                ? "Generating..."
                : checked
                ? "Proceed to Recommendations"
                : "Check availability"}
            </span>
            <span className="absolute inset-0 z-0 bg-gradient-to-r from-transparent via-white/[0.15] to-transparent -translate-x-full group-hover:translate-x-full transition-transform duration-700" />
          </button>

          <button
            type="button"
            onClick={() => router.push("/quiz/occasion")}
            disabled={loading || processing}
            className="btn-outline mt-3 h-[52px] w-full rounded-2xl text-[15px] font-semibold tracking-wide"
          >
            Back
          </button>
        </div>
      </div>
    </>
  );
}
