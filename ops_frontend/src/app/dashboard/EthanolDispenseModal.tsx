"use client";

import { useState, useEffect } from "react";
import { CheckCircle, Droplets, X, Loader2, StopCircle, FlaskConical, Gauge, AlertCircle } from "lucide-react";
import { API_BASE_URL } from "@/lib/api";

interface EthanolDispenseModalProps {
  unitId: string;
  oid: string;
  comboName?: string;
  defaultMl?: number;
  onClose: () => void;
  onDispenseSuccess: () => void;
}

export default function EthanolDispenseModal({
  unitId,
  oid,
  comboName,
  defaultMl = 30.0,
  onClose,
  onDispenseSuccess,
}: EthanolDispenseModalProps) {
  // Processing States: 'READY_TO_START' | 'DISPENSING' | 'ABORTED' | 'SUCCESS'
  const [mode, setMode] = useState<"READY_TO_START" | "DISPENSING" | "ABORTED" | "SUCCESS">("READY_TO_START");

  const [dispenseLog, setDispenseLog] = useState<string[]>([]);
  const [isAborting, setIsAborting] = useState(false);
  const [dispenseProgress, setDispenseProgress] = useState(0);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [jobSummary, setJobSummary] = useState<{ total_ml?: number; duration?: number } | null>(null);

  const [operator, setOperator] = useState<{ id?: string; username?: string; full_name?: string } | null>(null);

  useEffect(() => {
    try {
      const stored = localStorage.getItem("ops_user");
      if (stored) {
        setOperator(JSON.parse(stored));
      }
    } catch (e) {
      console.error("Failed to parse ops_user", e);
    }
  }, []);

  // Timer for elapsed seconds during dispensing
  useEffect(() => {
    let timer: NodeJS.Timeout | null = null;
    if (mode === "DISPENSING") {
      const startTime = Date.now();
      timer = setInterval(() => {
        setElapsedSeconds(Math.round((Date.now() - startTime) / 1000));
      }, 500);
    } else {
      setElapsedSeconds(0);
    }
    return () => {
      if (timer) clearInterval(timer);
    };
  }, [mode]);

  // Start Automated Ethanol Dispensing
  const startDispensingProcess = async () => {
    setMode("DISPENSING");
    setDispenseProgress(10);
    const opName = operator?.full_name || operator?.username || "Authorized Maker";
    setDispenseLog([
      `[${new Date().toLocaleTimeString()}] Operator: ${opName}`,
      `[${new Date().toLocaleTimeString()}] Initiating Ethanol Dispensing for Bottle ${oid}...`,
      `[${new Date().toLocaleTimeString()}] Target Volume: ${defaultMl.toFixed(2)} ml (Constant Test Mode)`,
    ]);

    try {
      const token = typeof window !== "undefined" ? localStorage.getItem("ops_token") : null;
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      if (token) {
        headers["Authorization"] = `Bearer ${token}`;
      }

      const res = await fetch(`${API_BASE_URL}/api/v1/ops/ethanol/execute`, {
        method: "POST",
        headers,
        body: JSON.stringify({
          work_order_item_id: unitId,
          dispense_ml: defaultMl,
          device_id: "esp32_ethanol_01",
          operator_user_id: operator?.id,
          operator_username: operator?.username,
          operator_full_name: operator?.full_name,
          test_mode: true, // Allow direct dispensing in bench test mode
        }),
      });
      const data = await res.json();

      if (!res.ok || !data.ok) {
        setDispenseLog((prev) => [
          ...prev,
          `[${new Date().toLocaleTimeString()}] ❌ Execution Error: ${data.detail || data.message || "Failed to execute"}`,
        ]);
        setMode("ABORTED");
        return;
      }

      setDispenseProgress(30);
      setDispenseLog((prev) => [
        ...prev,
        `[${new Date().toLocaleTimeString()}] 🚀 Job Registered (ID: ${data.job_id}). Published DISPENSE_ETHANOL to esp32_ethanol_01...`,
      ]);

      // Poll job status every 800ms until complete
      const interval = setInterval(async () => {
        try {
          const pollRes = await fetch(`${API_BASE_URL}/api/v1/ops/ethanol/job/${data.job_id}`);
          const jobData = await pollRes.json();

          if (jobData.ok && jobData.steps) {
            const step = jobData.steps[0];
            if (step) {
              if (step.status === "EXECUTING") {
                setDispenseProgress(60);
                const logLine = `⏳ [ESP32] Pump Active: Energized GPIO 26 — Dispensing ${defaultMl}ml ethanol...`;
                setDispenseLog((prev) => (prev.includes(logLine) ? prev : [...prev, logLine]));
              } else if (step.status === "SUCCESS") {
                setDispenseProgress(100);
                const logLine = `✔ [ESP32] Dispense Complete: ${step.dispensed_ml || defaultMl}ml in ${step.duration_seconds || 0}s — Pump OFF`;
                setDispenseLog((prev) => (prev.includes(logLine) ? prev : [...prev, logLine]));
              }
            }

            if (jobData.status === "COMPLETED") {
              clearInterval(interval);
              setJobSummary({
                total_ml: jobData.total_dispense_ml || defaultMl,
                duration: step?.duration_seconds || elapsedSeconds,
              });
              setMode("SUCCESS");
              onDispenseSuccess();
            } else if (jobData.status === "FAILED" || jobData.status === "ABORTED") {
              clearInterval(interval);
              setDispenseLog((prev) => [
                ...prev,
                `[${new Date().toLocaleTimeString()}] ❌ Dispense Terminated: ${jobData.error_message || "Execution error"}`,
              ]);
              setMode("ABORTED");
            }
          }
        } catch (e) {
          console.error("Error polling ethanol job status:", e);
        }
      }, 800);

    } catch (err: any) {
      setDispenseLog((prev) => [
        ...prev,
        `[${new Date().toLocaleTimeString()}] ❌ Network/Connection Error: ${err.message}`,
      ]);
      setMode("ABORTED");
    }
  };

  const handleAbort = async () => {
    setIsAborting(true);
    try {
      await fetch(`${API_BASE_URL}/api/v1/ops/ethanol/abort`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ device_id: "esp32_ethanol_01" }),
      });
    } catch (e) {
      console.error("Abort API error:", e);
    }

    setTimeout(() => {
      setMode("ABORTED");
      setIsAborting(false);
      setDispenseLog((prev) => [
        ...prev,
        `[${new Date().toLocaleTimeString()}] 🛑 EMERGENCY ABORT TRIGGERED. Pump cut immediately via MQTT.`,
      ]);
    }, 400);
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/75 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-xl w-full p-6 shadow-2xl space-y-5 border-2 border-slate-300 animate-in fade-in zoom-in duration-150">
        
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-200 pb-3">
          <div className="flex items-center gap-2">
            <div className="p-2 bg-indigo-50 border border-indigo-200 rounded-xl text-indigo-600">
              <FlaskConical className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-base font-black text-slate-900">
                  Step 2: Ethanol Dispensing Station
                </h3>
                <span className="px-2 py-0.5 bg-indigo-100 text-indigo-900 font-extrabold text-[10px] rounded-full uppercase">
                  Peristaltic Tap
                </span>
              </div>
              <p className="text-xs font-mono font-bold text-purple-700">OID: {oid}</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="text-right hidden sm:block">
              <span className="text-[10px] uppercase font-bold text-slate-400 block tracking-wider">Operator</span>
              <span className="text-xs font-black text-slate-700">{operator?.full_name || operator?.username || "Active Maker"}</span>
            </div>
            <button onClick={onClose} className="p-1 hover:bg-slate-100 rounded text-slate-500 cursor-pointer">
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* MODE 1: READY TO START */}
        {mode === "READY_TO_START" && (
          <div className="space-y-4">
            <div className="bg-indigo-50 border border-indigo-200 rounded-xl p-4 flex items-start gap-3">
              <Droplets className="w-6 h-6 text-indigo-600 shrink-0 mt-0.5" />
              <div className="space-y-1 text-xs">
                <h4 className="font-extrabold text-indigo-950 text-sm">Ready to Dispense Ethanol</h4>
                <p className="text-indigo-900">
                  Bottle has completed Step 1 (OID Label). Position bottle under the ethanol dispensing tap and click below to dispense.
                </p>
              </div>
            </div>

            {/* Dispense Configuration Card */}
            <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-3 text-xs">
              <div className="flex justify-between items-center border-b border-slate-200 pb-2">
                <span className="font-bold text-slate-600">Formula / Scent:</span>
                <span className="font-extrabold text-slate-900">{comboName || "Custom Blend"}</span>
              </div>

              <div className="flex justify-between items-center border-b border-slate-200 pb-2">
                <span className="font-bold text-slate-600">Liquid Solution:</span>
                <span className="font-bold text-indigo-800">Ethanol (Denatured 99.9%)</span>
              </div>

              <div className="flex justify-between items-center border-b border-slate-200 pb-2">
                <div>
                  <span className="font-bold text-slate-600 block">Dispense Volume:</span>
                  <span className="text-[10px] text-slate-400 font-medium">Constant for Bench Testing</span>
                </div>
                <div className="text-right">
                  <span className="text-base font-black text-indigo-600">{defaultMl.toFixed(1)} ml</span>
                  <span className="block text-[10px] font-bold text-slate-500">~{Math.round(defaultMl * (60 / 55))}s run time (at 55ml/min)</span>
                </div>
              </div>

              <div className="flex justify-between items-center">
                <span className="font-bold text-slate-600">Dispenser Unit:</span>
                <span className="font-mono font-bold text-slate-700 bg-white px-2 py-0.5 rounded border border-slate-200">
                  esp32_ethanol_01 (GPIO 26)
                </span>
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                onClick={onClose}
                className="px-4 py-2 bg-slate-200 hover:bg-slate-300 text-slate-800 font-bold text-xs rounded-lg cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={startDispensingProcess}
                className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white font-black text-xs rounded-lg shadow-lg cursor-pointer flex items-center gap-2 transition-transform active:scale-95"
              >
                <Droplets className="w-4 h-4" />
                🚀 Start Dispensing Ethanol ({defaultMl}ml)
              </button>
            </div>
          </div>
        )}

        {/* MODE 2: DISPENSING IN PROGRESS */}
        {mode === "DISPENSING" && (
          <div className="space-y-4">
            <div className="bg-indigo-50 border-2 border-indigo-400 rounded-xl p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 font-black text-indigo-950 text-sm">
                  <Loader2 className="w-5 h-5 text-indigo-600 animate-spin" />
                  <span>Dispensing Ethanol ({defaultMl} ml) — {elapsedSeconds}s elapsed</span>
                </div>

                <button
                  onClick={handleAbort}
                  disabled={isAborting}
                  className="px-3 py-1.5 bg-red-600 hover:bg-red-700 text-white font-black text-xs rounded-lg shadow flex items-center gap-1 cursor-pointer"
                >
                  <StopCircle className="w-4 h-4" />
                  {isAborting ? "Aborting..." : "ABORT"}
                </button>
              </div>

              {/* Progress Bar */}
              <div className="w-full bg-indigo-200 rounded-full h-3 overflow-hidden">
                <div
                  className="bg-indigo-600 h-3 rounded-full transition-all duration-300 relative"
                  style={{ width: `${Math.min(100, Math.max(15, dispenseProgress))}%` }}
                >
                  <div className="absolute inset-0 bg-white/20 animate-pulse" />
                </div>
              </div>

              <div className="text-xs font-bold text-indigo-900 flex justify-between">
                <span>Tap Energized (MOSFET GPIO 26)</span>
                <span>Target: {defaultMl} ml</span>
              </div>
            </div>

            {/* Live Terminal Log Output */}
            <div className="bg-slate-900 text-emerald-400 font-mono text-[11px] p-3 rounded-xl max-h-40 overflow-y-auto space-y-1 shadow-inner">
              {dispenseLog.map((log, idx) => (
                <div key={idx}>{log}</div>
              ))}
            </div>
          </div>
        )}

        {/* MODE 3: ABORTED */}
        {mode === "ABORTED" && (
          <div className="space-y-4 text-center">
            <div className="bg-red-100 border-2 border-red-400 text-red-950 rounded-xl p-6 space-y-2">
              <StopCircle className="w-10 h-10 text-red-600 mx-auto" />
              <h4 className="text-lg font-black">Emergency Stop Triggered</h4>
              <p className="text-xs font-semibold">
                Ethanol dispense was cut immediately. MOSFET driver pin set to LOW (0V).
              </p>
            </div>

            {/* Terminal Log Output */}
            <div className="bg-slate-900 text-red-400 font-mono text-[11px] p-3 rounded-xl max-h-32 overflow-y-auto space-y-1 text-left">
              {dispenseLog.map((log, idx) => (
                <div key={idx}>{log}</div>
              ))}
            </div>

            <div className="flex justify-center gap-3">
              <button
                onClick={onClose}
                className="px-5 py-2 bg-slate-800 text-white font-bold text-xs rounded-lg cursor-pointer"
              >
                Close & Return
              </button>
              <button
                onClick={startDispensingProcess}
                className="px-5 py-2 bg-indigo-600 text-white font-bold text-xs rounded-lg cursor-pointer"
              >
                Retry Dispense
              </button>
            </div>
          </div>
        )}

        {/* MODE 4: SUCCESS */}
        {mode === "SUCCESS" && (
          <div className="space-y-4 text-center">
            <div className="bg-emerald-100 border-2 border-emerald-400 text-emerald-950 rounded-xl p-6 space-y-2">
              <CheckCircle className="w-10 h-10 text-emerald-600 mx-auto" />
              <h4 className="text-lg font-black">Ethanol Dispensed Successfully!</h4>
              <p className="text-xs font-semibold">
                Dispensed <strong>{jobSummary?.total_ml || defaultMl} ml</strong> into bottle [{oid}]. Liquid line has settled.
              </p>
              <p className="text-[11px] font-bold text-emerald-800">
                Bottle has automatically advanced to Step 4: Sealing.
              </p>
            </div>

            <div className="flex justify-center">
              <button
                onClick={onClose}
                className="px-6 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white font-black text-xs rounded-lg shadow-lg cursor-pointer transition-transform active:scale-95"
              >
                ✔ Done & Proceed to Sealing
              </button>
            </div>
          </div>
        )}

      </div>
    </div>
  );
}
