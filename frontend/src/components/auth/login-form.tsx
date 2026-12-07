"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import { motion, AnimatePresence } from "framer-motion";
import OTPModal from "./otp-modal";

const INDIAN_MOBILE_REGEX = /^[6-9]\d{9}$/;
const SDK_POLL_INTERVAL_MS = 150;
const SDK_MAX_POLL_ATTEMPTS = 100; // ~15 seconds max wait

const containerVariants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.1 } },
};

const itemVariants = {
  hidden: { opacity: 0, y: 16 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.45, ease: [0.4, 0, 0.2, 1] as const },
  },
};

export default function LoginForm() {
  const [phone, setPhone] = useState("");
  const [openOTP, setOpenOTP] = useState(false);
  const [msgReady, setMsgReady] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState("");

  
  useEffect(() => {
    let attempts = 0;

    const tryInitialize = (): boolean => {
      if (window.__msg91Initialized) {
        setMsgReady(true);
        return true;
      }

      const widgetId = process.env.NEXT_PUBLIC_MSG91_WIDGET_ID;
      const tokenAuth = process.env.NEXT_PUBLIC_MSG91_TOKEN_AUTH;

      if (!widgetId || !tokenAuth) {
        setError("Verification configuration is missing. Please check frontend .env.");
        return true;
      }

      if (!window.initSendOTP) {
        return false;
      }

      const configuration = {
        widgetId,
        tokenAuth,
        exposeMethods: true,
        // captchaRenderId: "msg91-captcha", // Disabled captcha
        success: (data: unknown) => {
          console.log("SUCCESS", data);
        },
        failure: (err: unknown) => {
          console.log("FAILURE", err);
        },
      };

      window.initSendOTP(configuration);
      window.__msg91Initialized = true;
      setMsgReady(true);
      return true;
    };

    const initialTimer = setTimeout(() => {
      if (tryInitialize()) return;

      const interval = setInterval(() => {
        attempts += 1;
        if (tryInitialize()) {
          clearInterval(interval);
        } else if (attempts >= SDK_MAX_POLL_ATTEMPTS) {
          clearInterval(interval);
          setError("Unable to load verification service. Please refresh the page.");
        }
      }, SDK_POLL_INTERVAL_MS);

      cleanupInterval = () => clearInterval(interval);
    }, 0);

    let cleanupInterval: (() => void) | undefined;

    return () => {
      clearTimeout(initialTimer);
      cleanupInterval?.();
    };
  }, []);


  const handleContinue = () => {
    if (!INDIAN_MOBILE_REGEX.test(phone)) {
      setError("Please enter a valid 10-digit mobile number.");
      return;
    }

    if (!window.sendOtp) {
      setError("Verification service is not ready yet. Please try again.");
      return;
    }

    setError("");
    setIsSending(true);
    window.sendOtp(
      `91${phone}`,
      (data) => {
        console.log("OTP SENT", data);
        setIsSending(false);
        setOpenOTP(true);
      },
      (err) => {
        console.log("OTP ERROR", err);
        setIsSending(false);
        setError("Could not send OTP. Please check your number and try again.");
      },
    );
  };

  const handleSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!isDisabled) {
      handleContinue();
    }
  };

  const isDisabled = !msgReady || phone.trim().length < 10 || isSending;

  /* Format phone for display: 98765 43210 */
  const formatPhone = (raw: string) => {
    const d = raw.replace(/\D/g, "").slice(0, 10);
    if (d.length > 5) return d.slice(0, 5) + " " + d.slice(5);
    return d;
  };

  const handlePhoneChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const digits = e.target.value.replace(/\D/g, "").slice(0, 10);
    setPhone(digits);
    if (error) setError("");
  };

  return (
    <>
      <main className="flex min-h-[100dvh] md:min-h-[710px] flex-col px-6 md:px-8 bg-transparent">

        {/* ── Top: Brand ── */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 1.4 }}
          className="flex items-center gap-2 pt-[max(1.25rem,env(safe-area-inset-top))] mt-4 md:mt-6"
        >
          <Image
            src="/assets/logo.png"
            alt="Crafted Sprays Logo"
            width={40}
            height={40}
            className="h-10 w-auto"
            priority
          />
          <span className="heading-serif text-[19px] tracking-[.03em] text-[#f3efe8] font-semibold">
            Crafted Sprays
          </span>
        </motion.div>

        {/* ── Middle: Main content (vertically centered) ── */}
        <motion.div
          variants={containerVariants}
          initial="hidden"
          animate="visible"
          className="flex flex-1 flex-col justify-center py-8 md:py-10"
        >
          {/* Eyebrow */}
          <motion.p
            variants={itemVariants}
            className="text-[11px] font-semibold uppercase tracking-[0.18em] text-gold"
          >
            Begin Your Discovery
          </motion.p>

          {/* Heading */}
          <motion.h1
            variants={itemVariants}
            className="heading-serif text-[36px] md:text-[40px] leading-[1.1] tracking-[-0.02em] text-[#f3efe8] mt-3"
          >
            Let&rsquo;s Start
            <br />
            With You.
          </motion.h1>

          {/* Description */}
          <motion.p
            variants={itemVariants}
            className="mt-4 text-[15px] leading-[1.6] text-text-secondary max-w-[340px]"
          >
            Enter your mobile number to begin your personalised fragrance discovery.
          </motion.p>

          <form onSubmit={handleSubmit} noValidate>
            {/* Phone input */}
            <motion.div variants={itemVariants} className="mt-8">
              <label
                htmlFor="phone-input"
                className="block text-[11px] font-semibold uppercase tracking-[0.12em] text-text-secondary mb-2"
              >
                Mobile Number
              </label>

              <div className="flex items-center gap-0 rounded-2xl border border-border bg-[#1d1a17]/60 backdrop-blur-md overflow-hidden transition-all duration-300 focus-within:border-gold focus-within:shadow-[0_0_0_4px_rgba(196,130,58,0.15)]">
                {/* Country code */}
                <div className="flex items-center justify-center bg-[#24201d]/50 px-4 h-[52px] border-r border-border shrink-0">
                  <span className="text-[14px] font-semibold text-[#f3efe8] select-none">+91</span>
                </div>

                {/* Input */}
                <input
                  id="phone-input"
                  type="tel"
                  inputMode="numeric"
                  autoComplete="tel-national"
                  placeholder="98765 43210"
                  value={formatPhone(phone)}
                  onChange={handlePhoneChange}
                  className="h-[52px] flex-1 px-4 text-[17px] font-medium text-[#f3efe8] bg-transparent outline-none placeholder:text-text-secondary/30"
                />
              </div>

              {/* Error feedback */}
              <AnimatePresence>
                {error && (
                  <motion.p
                    initial={{ opacity: 0, y: -6 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -6 }}
                    className="mt-2.5 text-[13px] font-medium text-error"
                  >
                    {error}
                  </motion.p>
                )}
              </AnimatePresence>

              {/* Captcha — disabled in MSG91 SDK
              <div
              id="msg91-captcha"
              className="mt-4 flex justify-center rounded-xl border border-border bg-[#24201d]/50 p-3"
              />
              */}
            </motion.div>

            {/* Continue button */}
            <motion.div variants={itemVariants} className="mt-5">
              <button
                type="submit"
                disabled={isDisabled}
                className="group btn-gold w-full h-[52px] rounded-2xl text-[15px] font-semibold tracking-wide relative overflow-hidden active:scale-[0.98] disabled:active:scale-100"
              >
                <span className="relative z-10 flex items-center justify-center gap-1.5">
                  {!msgReady
                    ? "Preparing..."
                    : isSending
                      ? "Sending OTP..."
                      : "Continue →"}
                </span>
                <span className="absolute inset-0 z-0 bg-gradient-to-r from-transparent via-white/[0.15] to-transparent -translate-x-full group-hover:translate-x-full transition-transform duration-700" />
              </button>
            </motion.div>
          </form>

          {/* Helper text */}
          <motion.p
            variants={itemVariants}
            className="mt-4 text-center text-[12px] text-text-secondary/50"
          >
            We&rsquo;ll send you a one-time verification code
          </motion.p>
        </motion.div>

        {/* ── Bottom: Tagline ── */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.5, duration: 0.5 }}
          className="pb-[max(1.25rem,env(safe-area-inset-bottom))] md:pb-6"
        >
          <div className="flex items-center gap-3 mb-4">
            <div className="h-px flex-1 bg-border/40" />
            <span className="text-gold text-sm">✦</span>
            <div className="h-px flex-1 bg-border/40" />
          </div>

          <p className="text-center text-[12px] leading-[1.7] text-text-secondary/60">
            A few thoughtful questions.
            <br />
            A fragrance crafted around you.
          </p>
        </motion.div>
      </main>

      <OTPModal open={openOTP} onClose={() => setOpenOTP(false)} />
    </>
  );
}
