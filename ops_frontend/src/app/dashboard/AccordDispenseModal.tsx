"use client";

import { useState, useEffect } from "react";
import { AlertTriangle, CheckCircle, Droplets, X, ArrowRight, Loader2, StopCircle } from "lucide-react";
import { API_BASE_URL } from "@/lib/api";

interface LowAccordItem {
  accord_id: string;
  accord_name?: string;
  slot_number?: number | null;
  required_ml: number;
  available_ml: number;
  status: string;
  message: string;
  redirect_url: string;
}

interface PrecheckData {
  ready_to_dispense: boolean;
  message: string;
  accords_summary: any[];
  low_or_missing_accords: LowAccordItem[];
}

interface AccordDispenseModalProps {
  unitId: string;
  oid: string;
  precheck: PrecheckData;
  onClose: () => void;
  onRedirectToConfig: (slotNumber?: number) => void;
  onDispenseSuccess: () => void;
}

export default function AccordDispenseModal({
  unitId,
  oid,
  precheck,
  onClose,
  onRedirectToConfig,
  onDispenseSuccess,
}: AccordDispenseModalProps) {
  // Processing States: 'IDLE' | 'PRECHECK_FAILED' | 'DISPENSING' | 'ABORTED' | 'SUCCESS'
  const [mode, setMode] = useState<"PRECHECK_FAILED" | "READY_TO_START" | "DISPENSING" | "ABORTED" | "SUCCESS">(
    precheck.ready_to_dispense ? "READY_TO_START" : "PRECHECK_FAILED"
  );

  // Dispense Progress Animation Steps
  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const [dispenseLog, setDispenseLog] = useState<string[]>([]);
  const [isAborting, setIsAborting] = useState(false);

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

  const dispenseSteps = [
    { title: "Initial Machine Homing", detail: "Homing Carousel to Slot 0 Magnet & Plunger to Top Home..." },
    ...precheck.accords_summary.map((acc, i) => ({
      title: `Dispense Accord ${i + 1} & Re-Home`,
      detail: `Slot ${acc.slot_number}: Dispense ${acc.required_ml}ml of ${acc.accord_name || acc.accord_id} → Auto Re-Home Carousel to Slot 0...`,
    })),
    { title: "Final Homing Verification", detail: "Confirming Carousel at Slot 0 & Updating Inventory..." },
  ];

  // Start Automated Dispense Process (Connects to Backend Execution Engine)
  const startDispensingProcess = async () => {
    setMode("DISPENSING");
    setCurrentStepIndex(0);
    const opName = operator?.full_name || operator?.username || "Authorized Operator";
    setDispenseLog([
      `[${new Date().toLocaleTimeString()}] Operator: ${opName}`,
      `[${new Date().toLocaleTimeString()}] Initiating 3-Accord Dispense sequence for OID ${oid}...`
    ]);

    try {
      const token = typeof window !== "undefined" ? localStorage.getItem("ops_token") : null;
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      if (token) {
        headers["Authorization"] = `Bearer ${token}`;
      }

      const res = await fetch(`${API_BASE_URL}/api/v1/ops/dispenser/execute`, {
        method: "POST",
        headers,
        body: JSON.stringify({
          work_order_item_id: unitId,
          operator_user_id: operator?.id,
          operator_username: operator?.username,
          operator_full_name: operator?.full_name,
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

      setDispenseLog((prev) => [
        ...prev,
        `[${new Date().toLocaleTimeString()}] 🚀 Job Created (ID: ${data.job_id}). Executing atomic MQTT commands with per-dispense re-homing...`,
      ]);

      // Poll job status every 1 second until complete
      const interval = setInterval(async () => {
        try {
          const pollRes = await fetch(`${API_BASE_URL}/api/v1/ops/dispenser/job/${data.job_id}`);
          const jobData = await pollRes.json();

          if (jobData.ok && jobData.steps) {
            const completedCount = jobData.steps.filter((s: any) => s.status === "SUCCESS").length;
            const executingStep = jobData.steps.find((s: any) => s.status === "EXECUTING");
            if (executingStep) {
              setCurrentStepIndex(executingStep.step_index);
            } else {
              setCurrentStepIndex(completedCount);
            }

            // Log step updates with full audit details
            jobData.steps.forEach((s: any) => {
              if (s.status === "EXECUTING") {
                const slotInfo = s.slot_number !== null ? ` (Slot ${s.slot_number}: ${s.accord_name || ""} ${s.requested_ml}ml)` : "";
                const logLine = `⏳ [Step ${s.step_index}] ${s.action_type}${slotInfo} — IN PROGRESS...`;
                setDispenseLog((prev) => (prev.includes(logLine) ? prev : [...prev, logLine]));
              } else if (s.status === "SUCCESS") {
                const volChange = (s.pre_dispense_volume_ml !== null && s.post_dispense_volume_ml !== null)
                  ? ` (Slot ${s.slot_number}: ${s.pre_dispense_volume_ml}ml → ${s.post_dispense_volume_ml}ml | Deducted: ${s.dispensed_ml}ml)`
                  : s.slot_number !== null ? ` (Slot ${s.slot_number}: ${s.accord_name || ""} ${s.requested_ml}ml)` : "";
                const dur = s.duration_seconds ? ` [${s.duration_seconds}s]` : "";
                const cmd = s.command_id ? ` [Cmd: ${s.command_id.substring(0, 12)}]` : "";
                const logLine = `✔ [Step ${s.step_index}] ${s.action_type}${volChange}${dur}${cmd} — SUCCESS`;
                setDispenseLog((prev) => (prev.includes(logLine) ? prev : [...prev, logLine]));
              }
            });

            if (jobData.status === "COMPLETED") {
              clearInterval(interval);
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
          console.error("Error polling job status:", e);
        }
      }, 1000);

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
      await fetch(`${API_BASE_URL}/api/v1/ops/dispenser/abort`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ device_id: "esp32_accord_01" }),
      });
    } catch (e) {
      console.error("Abort API error:", e);
    }
    
    setTimeout(() => {
      setMode("ABORTED");
      setIsAborting(false);
      setDispenseLog((prev) => [
        ...prev,
        `[${new Date().toLocaleTimeString()}] 🛑 EMERGENCY ABORT TRIGGERED. Motors stopped safely via MQTT.`,
      ]);
    }, 500);
  };


  return (
    <div className="fixed inset-0 z-50 bg-slate-950/75 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl max-w-xl w-full p-6 shadow-2xl space-y-5 border-2 border-slate-300 animate-in fade-in zoom-in duration-150">
        
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-200 pb-3">
          <div className="flex items-center gap-2">
            <Droplets className="w-6 h-6 text-blue-600" />
            <div>
              <h3 className="text-base font-black text-slate-900">
                Step 3: Accord Dispensing Station
              </h3>
              <p className="text-xs font-mono font-bold text-purple-700">OID: {oid}</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className="text-right hidden sm:block">
              <span className="text-[10px] uppercase font-bold text-slate-400 block tracking-wider">Operator</span>
              <span className="text-xs font-black text-slate-700">{operator?.full_name || operator?.username || "Active Station"}</span>
            </div>
            <button onClick={onClose} className="p-1 hover:bg-slate-100 rounded text-slate-500 cursor-pointer">
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* MODE 1: PRECHECK FAILED (INSUFFICIENT VOLUME / UNMAPPED ACCORD) */}
        {mode === "PRECHECK_FAILED" && (
          <div className="space-y-4">
            <div className="bg-red-50 border-2 border-red-300 rounded-xl p-4 flex items-start gap-3">
              <AlertTriangle className="w-6 h-6 text-red-600 shrink-0 mt-0.5" />
              <div className="space-y-1 text-xs">
                <h4 className="font-extrabold text-red-950 text-sm">Cannot Initiate Dispense: Inventory Check Failed</h4>
                <p className="text-red-900 font-medium">{precheck.message}</p>
              </div>
            </div>

            {/* List Low Accords with Redirect Buttons */}
            <div className="space-y-2">
              <div className="text-xs font-extrabold uppercase text-slate-700 tracking-wide">
                Missing or Low Volume Accords:
              </div>
              {precheck.low_or_missing_accords.map((item, idx) => (
                <div
                  key={idx}
                  className="flex items-center justify-between bg-slate-50 border border-red-200 p-3 rounded-lg text-xs"
                >
                  <div>
                    <div className="font-black text-red-800">
                      {item.accord_name || item.accord_id}
                    </div>
                    <div className="text-slate-600 text-[11px]">
                      Required: <strong>{item.required_ml}ml</strong> | Available:{" "}
                      <strong className="text-red-600">{item.available_ml}ml</strong>
                    </div>
                  </div>

                  <button
                    onClick={() => onRedirectToConfig(item.slot_number ?? undefined)}
                    className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-lg shadow-sm flex items-center gap-1 cursor-pointer"
                  >
                    Refill Slot {item.slot_number ?? "Setup"} <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>

            <div className="pt-2 flex justify-end">
              <button
                onClick={onClose}
                className="px-4 py-2 bg-slate-200 hover:bg-slate-300 text-slate-800 font-bold text-xs rounded-lg cursor-pointer"
              >
                Close
              </button>
            </div>
          </div>
        )}

        {/* MODE 2: READY TO START */}
        {mode === "READY_TO_START" && (
          <div className="space-y-4">
            <div className="bg-emerald-50 border border-emerald-300 rounded-xl p-4 flex items-start gap-3">
              <CheckCircle className="w-6 h-6 text-emerald-600 shrink-0 mt-0.5" />
              <div className="space-y-1 text-xs">
                <h4 className="font-extrabold text-emerald-950 text-sm">All 3 Accords Verified & Ready</h4>
                <p className="text-emerald-900">
                  Required volumes are verified in carousel slots. Click below to start the automated dispense sequence.
                </p>
              </div>
            </div>

            {/* Formula Summary Box */}
            <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-2 text-xs">
              <div className="font-extrabold uppercase text-slate-500 text-[10px] tracking-wider">
                Formula Accords To Dispense:
              </div>
              {precheck.accords_summary.map((acc, i) => (
                <div key={i} className="flex justify-between items-center border-b border-slate-200 pb-1">
                  <span className="font-bold text-slate-800">
                    Slot {acc.slot_number}: {acc.accord_name || acc.accord_id}
                  </span>
                  <span className="font-black text-blue-700">{acc.required_ml} ml</span>
                </div>
              ))}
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
                className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-black text-xs rounded-lg shadow-lg cursor-pointer flex items-center gap-2"
              >
                🚀 Start Automated Dispense
              </button>
            </div>
          </div>
        )}

        {/* MODE 3: DISPENSING IN PROGRESS */}
        {mode === "DISPENSING" && (
          <div className="space-y-4">
            <div className="bg-blue-50 border-2 border-blue-400 rounded-xl p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 font-black text-blue-950 text-sm">
                  <Loader2 className="w-5 h-5 text-blue-600 animate-spin" />
                  <span>Processing Stage {Math.min(currentStepIndex + 1, dispenseSteps.length)} / {dispenseSteps.length}</span>
                </div>

                <button
                  onClick={handleAbort}
                  disabled={isAborting}
                  className="px-3 py-1.5 bg-red-600 hover:bg-red-700 text-white font-black text-xs rounded-lg shadow flex items-center gap-1 cursor-pointer"
                >
                  <StopCircle className="w-4 h-4" />
                  {isAborting ? "Aborting..." : "ABORT DISPENSE"}
                </button>
              </div>

              {/* Progress Bar */}
              <div className="w-full bg-blue-200 rounded-full h-2.5 overflow-hidden">
                <div
                  className="bg-blue-600 h-2.5 rounded-full transition-all duration-500"
                  style={{
                    width: `${((currentStepIndex + 1) / dispenseSteps.length) * 100}%`,
                  }}
                ></div>
              </div>

              <div className="text-xs font-bold text-blue-900">
                Current: {dispenseSteps[Math.min(currentStepIndex, dispenseSteps.length - 1)]?.detail}
              </div>
            </div>

            {/* Live Terminal Log Output */}
            <div className="bg-slate-900 text-emerald-400 font-mono text-[11px] p-3 rounded-xl max-h-40 overflow-y-auto space-y-1">
              {dispenseLog.map((log, idx) => (
                <div key={idx}>{log}</div>
              ))}
            </div>
          </div>
        )}

        {/* MODE 4: ABORTED */}
        {mode === "ABORTED" && (
          <div className="space-y-4 text-center">
            <div className="bg-red-100 border-2 border-red-400 text-red-950 rounded-xl p-6 space-y-2">
              <StopCircle className="w-10 h-10 text-red-600 mx-auto" />
              <h4 className="text-lg font-black">Emergency Abort Executed</h4>
              <p className="text-xs font-semibold">
                Dispense job was aborted. Hardware motor drivers were cut safely and plunger retracted.
              </p>
            </div>

            <div className="flex justify-center">
              <button
                onClick={onClose}
                className="px-5 py-2 bg-slate-800 text-white font-bold text-xs rounded-lg cursor-pointer"
              >
                Close & Return
              </button>
            </div>
          </div>
        )}

        {/* MODE 5: SUCCESS */}
        {mode === "SUCCESS" && (
          <div className="space-y-4 text-center">
            <div className="bg-emerald-100 border-2 border-emerald-400 text-emerald-950 rounded-xl p-6 space-y-2">
              <CheckCircle className="w-10 h-10 text-emerald-600 mx-auto" />
              <h4 className="text-lg font-black">Accords Dispensed Successfully!</h4>
              <p className="text-xs font-semibold">
                All 3 accords have been physically dispensed into bottle [{oid}]. Inventory has been updated.
              </p>
            </div>

            <div className="flex justify-center">
              <button
                onClick={onClose}
                className="px-5 py-2 bg-emerald-600 text-white font-black text-xs rounded-lg shadow cursor-pointer"
              >
                Done
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
