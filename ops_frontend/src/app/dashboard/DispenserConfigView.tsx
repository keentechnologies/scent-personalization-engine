"use client";

import { useEffect, useState } from "react";
import { Wrench, CheckCircle, AlertTriangle, RefreshCw, Layers, Droplets, Save, X, ArrowRight } from "lucide-react";
import { API_BASE_URL } from "@/lib/api";

interface SlotItem {
  slot_number: number;
  accord_id: string | null;
  accord_name: string | null;
  current_volume_ml: number;
  max_capacity_ml: number;
  is_active: boolean;
  last_refilled_at: string | null;
}

interface MasterAccord {
  id: number;
  key: string;
  name: string;
  note_type: string;
}

interface PendingOverride {
  slot_number: number;
  current_accord_name: string;
  current_volume_ml: number;
  proposed_accord_id: string | null;
  proposed_accord_name: string;
  proposed_volume_ml: number;
}

export default function DispenserConfigView({ token }: { token?: string }) {
  const [slots, setSlots] = useState<SlotItem[]>([]);
  const [masterAccords, setMasterAccords] = useState<MasterAccord[]>([]);
  const [loading, setLoading] = useState(true);
  const [savingSlot, setSavingSlot] = useState<number | null>(null);
  
  // Local edit buffer
  const [editBuffer, setEditBuffer] = useState<Record<number, { accord_id: string; current_volume_ml: number }>>({});
  
  // Override Confirmation Modal
  const [overrideModal, setOverrideModal] = useState<PendingOverride | null>(null);
  
  // Alert Banner
  const [msg, setMsg] = useState<{ text: string; type: "success" | "error" | "warning" } | null>(null);
  
  // Search / Filter
  const [searchQuery, setSearchQuery] = useState("");

  // Precheck tester state
  const [precheckId, setPrecheckId] = useState("");
  const [precheckResult, setPrecheckResult] = useState<any>(null);
  const [runningPrecheck, setRunningPrecheck] = useState(false);

  useEffect(() => {
    fetchSlots();
  }, []);

  const fetchSlots = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/ops/dispenser/slots`);
      const data = await res.json();
      if (data.ok) {
        setSlots(data.slots);
        setMasterAccords(data.available_master_accords);
        
        // Initialize local edit buffer
        const buf: Record<number, { accord_id: string; current_volume_ml: number }> = {};
        data.slots.forEach((s: SlotItem) => {
          buf[s.slot_number] = {
            accord_id: s.accord_id || "",
            current_volume_ml: s.current_volume_ml,
          };
        });
        setEditBuffer(buf);
      }
    } catch (err) {
      console.error("Failed to fetch dispenser slots:", err);
      setMsg({ text: "Failed to connect to dispenser configuration backend.", type: "error" });
    } finally {
      setLoading(false);
    }
  };

  const handleSlotChange = (slot_number: number, field: "accord_id" | "current_volume_ml", value: any) => {
    setEditBuffer((prev) => ({
      ...prev,
      [slot_number]: {
        ...prev[slot_number],
        [field]: value,
      },
    }));
  };

  // Step 1: Click Save Slot -> Check if override confirmation modal is needed
  const initiateSaveSlot = (slot: SlotItem) => {
    const edit = editBuffer[slot.slot_number];
    if (!edit) return;

    const proposedAccordKey = edit.accord_id || null;
    const proposedVol = Number(edit.current_volume_ml) || 0;

    // Check if slot currently has an assignment or volume
    const isCurrentlyConfigured = slot.accord_id !== null || slot.current_volume_ml > 0;
    
    // Check if configuration is changing
    const isChangingAccord = proposedAccordKey !== slot.accord_id;
    const isChangingVol = proposedVol !== slot.current_volume_ml;

    if (isCurrentlyConfigured && (isChangingAccord || isChangingVol)) {
      const proposedObj = masterAccords.find((a) => a.key === proposedAccordKey);
      setOverrideModal({
        slot_number: slot.slot_number,
        current_accord_name: slot.accord_name || slot.accord_id || "Unassigned",
        current_volume_ml: slot.current_volume_ml,
        proposed_accord_id: proposedAccordKey,
        proposed_accord_name: proposedObj ? proposedObj.name : "Unassigned / Empty",
        proposed_volume_ml: proposedVol,
      });
      return;
    }

    // Direct save if no existing configuration to override
    executeSaveSlot(slot.slot_number, proposedAccordKey, proposedVol, false);
  };

  // Step 2: Execute Reconfiguration API Call
  const executeSaveSlot = async (
    slot_number: number,
    accord_id: string | null,
    current_volume_ml: number,
    override_confirmed: boolean
  ) => {
    setSavingSlot(slot_number);
    setMsg(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/ops/dispenser/slots/reconfigure`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          slot_number,
          accord_id,
          current_volume_ml,
          override_confirmed,
        }),
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to update slot");

      if (data.warning_required && !override_confirmed) {
        // Trigger modal from server warning
        const slot = slots.find((s) => s.slot_number === slot_number);
        const proposedObj = masterAccords.find((a) => a.key === accord_id);
        setOverrideModal({
          slot_number,
          current_accord_name: slot?.accord_name || "Unassigned",
          current_volume_ml: slot?.current_volume_ml || 0,
          proposed_accord_id: accord_id,
          proposed_accord_name: proposedObj ? proposedObj.name : "Unassigned",
          proposed_volume_ml: current_volume_ml,
        });
        return;
      }

      setMsg({
        text: `✅ ${data.message}`,
        type: "success",
      });

      setOverrideModal(null);
      fetchSlots(); // Refresh list
    } catch (err: any) {
      setMsg({ text: err.message || "Failed to save slot configuration", type: "error" });
    } finally {
      setSavingSlot(null);
    }
  };

  const handleConfirmOverride = () => {
    if (!overrideModal) return;
    executeSaveSlot(
      overrideModal.slot_number,
      overrideModal.proposed_accord_id,
      overrideModal.proposed_volume_ml,
      true
    );
  };

  // Run Precheck Guard Tester
  const handleRunPrecheck = async () => {
    if (!precheckId.trim()) return;
    setRunningPrecheck(true);
    setPrecheckResult(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/ops/dispenser/precheck`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ work_order_item_id: precheckId.trim() }),
      });
      const data = await res.json();
      setPrecheckResult(data);
    } catch (err: any) {
      setPrecheckResult({ ok: false, message: err.message || "Precheck request failed" });
    } finally {
      setRunningPrecheck(false);
    }
  };

  const configuredCount = slots.filter((s) => s.accord_id !== null).length;
  const totalVolume = slots.reduce((acc, s) => acc + (s.current_volume_ml || 0), 0);

  const filteredSlots = slots.filter((s) => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return (
      s.slot_number.toString() === q ||
      (s.accord_name && s.accord_name.toLowerCase().includes(q)) ||
      (s.accord_id && s.accord_id.toLowerCase().includes(q))
    );
  });

  return (
    <div className="space-y-6">
      
      {/* Top Banner / Stats */}
      <div className="bg-slate-900 text-white rounded-xl p-6 shadow-md border border-slate-800 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <Wrench className="w-5 h-5 text-amber-400" />
            <h2 className="text-xl font-black tracking-wide">Accord Dispenser Machine Configuration</h2>
          </div>
          <p className="text-xs text-slate-300">
            Map physical carousel slots (0-24) to master accords and maintain current syringe liquid volumes.
          </p>
        </div>

        <div className="flex items-center gap-4 bg-slate-800/80 p-3 rounded-lg border border-slate-700">
          <div className="text-center px-3 border-r border-slate-700">
            <div className="text-[10px] uppercase font-bold text-slate-400">Configured Slots</div>
            <div className="text-lg font-black text-amber-400">{configuredCount} / 25</div>
          </div>
          <div className="text-center px-3">
            <div className="text-[10px] uppercase font-bold text-slate-400">Total Fluid Volume</div>
            <div className="text-lg font-black text-emerald-400">{totalVolume.toFixed(1)} ml</div>
          </div>
          <button
            onClick={fetchSlots}
            className="p-2 bg-slate-700 hover:bg-slate-600 rounded text-slate-200 cursor-pointer"
            title="Refresh Machine Inventory"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Global Alert Message */}
      {msg && (
        <div
          className={`p-4 rounded-lg border text-sm font-bold flex items-center justify-between shadow ${
            msg.type === "success"
              ? "bg-emerald-100 border-emerald-400 text-emerald-950"
              : msg.type === "warning"
              ? "bg-amber-100 border-amber-400 text-amber-950"
              : "bg-red-100 border-red-400 text-red-950"
          }`}
        >
          <span>{msg.text}</span>
          <button onClick={() => setMsg(null)} className="text-xs opacity-70 hover:opacity-100 cursor-pointer">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Filter & Action Toolbar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3 bg-white p-4 rounded-xl border border-slate-300 shadow-sm">
        <div className="w-full sm:w-72">
          <input
            type="text"
            placeholder="Search slot # or accord name..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full text-xs px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-amber-500"
          />
        </div>

        <div className="flex items-center gap-2 text-xs font-bold text-slate-600">
          <span className="inline-block w-3 h-3 rounded-full bg-emerald-500"></span> Configured Slot
          <span className="inline-block w-3 h-3 rounded-full bg-slate-300 ml-2"></span> Unassigned Slot
        </div>
      </div>

      {/* Slots Table Grid */}
      {loading ? (
        <div className="bg-white border border-slate-300 p-12 rounded-xl text-center font-bold text-slate-500">
          Loading Carousel Slots...
        </div>
      ) : (
        <div className="bg-white border border-slate-300 rounded-xl shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-100 border-b border-slate-300 text-slate-700 font-extrabold uppercase tracking-wider">
                <tr>
                  <th className="py-3 px-4 w-28">Physical Slot</th>
                  <th className="py-3 px-4">Mapped Master Accord</th>
                  <th className="py-3 px-4 w-44">Current Volume (ml)</th>
                  <th className="py-3 px-4 w-36">Preset Fill</th>
                  <th className="py-3 px-4 w-32 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {filteredSlots.map((slot) => {
                  const edit = editBuffer[slot.slot_number] || {
                    accord_id: slot.accord_id || "",
                    current_volume_ml: slot.current_volume_ml,
                  };
                  const isConfigured = Boolean(slot.accord_id);
                  const isModified =
                    edit.accord_id !== (slot.accord_id || "") || edit.current_volume_ml !== slot.current_volume_ml;

                  return (
                    <tr
                      key={slot.slot_number}
                      className={`hover:bg-slate-50 transition-colors ${
                        isModified ? "bg-amber-50/50" : isConfigured ? "bg-emerald-50/30" : ""
                      }`}
                    >
                      {/* Slot Number */}
                      <td className="py-3 px-4 font-black">
                        <div className="flex items-center gap-2">
                          <span
                            className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-black text-white ${
                              isConfigured ? "bg-emerald-600" : "bg-slate-400"
                            }`}
                          >
                            {slot.slot_number}
                          </span>
                          <span className="text-slate-900">Slot {slot.slot_number}</span>
                        </div>
                      </td>

                      {/* Accord Dropdown */}
                      <td className="py-3 px-4">
                        <select
                          value={edit.accord_id}
                          onChange={(e) => handleSlotChange(slot.slot_number, "accord_id", e.target.value)}
                          className="w-full max-w-md text-xs font-semibold px-3 py-2 border border-slate-300 rounded-lg bg-white focus:ring-2 focus:ring-amber-500"
                        >
                          <option value="">-- Unassigned / Empty Slot --</option>
                          {masterAccords.map((acc) => {
                            const assignedSlot = slots.find(
                              (s) => s.accord_id === acc.key && s.slot_number !== slot.slot_number
                            );
                            const isAssignedElsewhere = Boolean(assignedSlot);

                            return (
                              <option
                                key={acc.key}
                                value={acc.key}
                                disabled={isAssignedElsewhere}
                                className={isAssignedElsewhere ? "text-slate-400 font-normal bg-slate-100" : ""}
                              >
                                [{acc.key}] {acc.name} ({acc.note_type} Note){" "}
                                {isAssignedElsewhere ? `— ⚠️ (Already in Slot ${assignedSlot?.slot_number})` : ""}
                              </option>
                            );
                          })}
                        </select>

                      </td>

                      {/* Volume Input */}
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2">
                          <input
                            type="number"
                            min="0"
                            max="50"
                            step="0.5"
                            value={edit.current_volume_ml}
                            onChange={(e) =>
                              handleSlotChange(slot.slot_number, "current_volume_ml", parseFloat(e.target.value) || 0)
                            }
                            className="w-24 text-xs font-bold px-3 py-2 border border-slate-300 rounded-lg bg-white focus:ring-2 focus:ring-amber-500"
                          />
                          <span className="text-xs font-bold text-slate-500">ml</span>
                        </div>
                      </td>

                      {/* Preset Fill Buttons */}
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-1">
                          <button
                            type="button"
                            onClick={() => handleSlotChange(slot.slot_number, "current_volume_ml", 50.0)}
                            className="px-2 py-1 text-[10px] font-bold bg-slate-200 hover:bg-emerald-200 text-slate-800 rounded cursor-pointer"
                          >
                            50ml
                          </button>
                          <button
                            type="button"
                            onClick={() => handleSlotChange(slot.slot_number, "current_volume_ml", 30.0)}
                            className="px-2 py-1 text-[10px] font-bold bg-slate-200 hover:bg-blue-200 text-slate-800 rounded cursor-pointer"
                          >
                            30ml
                          </button>
                          <button
                            type="button"
                            onClick={() => handleSlotChange(slot.slot_number, "current_volume_ml", 15.0)}
                            className="px-2 py-1 text-[10px] font-bold bg-slate-200 hover:bg-amber-200 text-slate-800 rounded cursor-pointer"
                          >
                            15ml
                          </button>
                          <button
                            type="button"
                            onClick={() => handleSlotChange(slot.slot_number, "current_volume_ml", 0.0)}
                            className="px-2 py-1 text-[10px] font-bold bg-slate-200 hover:bg-red-200 text-slate-800 rounded cursor-pointer"
                          >
                            0ml
                          </button>
                        </div>
                      </td>

                      {/* Action Button */}
                      <td className="py-3 px-4 text-right">
                        <button
                          onClick={() => initiateSaveSlot(slot)}
                          disabled={savingSlot === slot.slot_number}
                          className={`px-3 py-1.5 rounded-lg text-xs font-bold shadow-sm transition-all cursor-pointer ${
                            isModified
                              ? "bg-amber-600 hover:bg-amber-700 text-white"
                              : "bg-slate-800 hover:bg-slate-900 text-white"
                          }`}
                        >
                          {savingSlot === slot.slot_number ? "Saving..." : "Save Slot"}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Pre-Check Tester Guard Section */}
      <div className="bg-white border border-slate-300 rounded-xl p-5 shadow-sm space-y-3">
        <div className="flex items-center gap-2 border-b border-slate-200 pb-2">
          <Droplets className="w-5 h-5 text-blue-600" />
          <h3 className="text-sm font-extrabold text-slate-900">Pre-Check Guard Tester</h3>
        </div>

        <p className="text-xs text-slate-600">
          Enter a Work Order Item ID to verify if its 3 accords exist in the machine with sufficient volume.
        </p>

        <div className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            placeholder="Paste Work Order Item ID..."
            value={precheckId}
            onChange={(e) => setPrecheckId(e.target.value)}
            className="flex-1 text-xs px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500"
          />
          <button
            onClick={handleRunPrecheck}
            disabled={runningPrecheck || !precheckId.trim()}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-lg shadow cursor-pointer disabled:opacity-50"
          >
            {runningPrecheck ? "Running Precheck..." : "Run Precheck Validation"}
          </button>
        </div>

        {/* Precheck Output Display */}
        {precheckResult && (
          <div
            className={`p-4 rounded-xl border text-xs space-y-2 ${
              precheckResult.ready_to_dispense
                ? "bg-emerald-50 border-emerald-300 text-emerald-950"
                : "bg-red-50 border-red-300 text-red-950"
            }`}
          >
            <div className="flex items-center gap-2 font-bold text-sm">
              {precheckResult.ready_to_dispense ? (
                <>
                  <CheckCircle className="w-5 h-5 text-emerald-600" />
                  <span>Ready to Dispense All 3 Accords</span>
                </>
              ) : (
                <>
                  <AlertTriangle className="w-5 h-5 text-red-600" />
                  <span>Dispense Blocked: Refill / Reconfiguration Required</span>
                </>
              )}
            </div>

            <p className="font-semibold">{precheckResult.message}</p>

            {/* Missing or Low Volume Warnings with Redirect Link */}
            {precheckResult.low_or_missing_accords && precheckResult.low_or_missing_accords.length > 0 && (
              <div className="mt-3 space-y-2">
                <div className="font-bold text-slate-800 uppercase tracking-wide text-[10px]">
                  Refill Needed For:
                </div>
                {precheckResult.low_or_missing_accords.map((item: any, idx: number) => (
                  <div
                    key={idx}
                    className="flex flex-col sm:flex-row sm:items-center justify-between bg-white p-3 rounded-lg border border-red-200 gap-2"
                  >
                    <div>
                      <span className="font-extrabold text-red-700">
                        {item.accord_name || item.accord_id}
                      </span>{" "}
                      (Required: {item.required_ml}ml | Available: {item.available_ml}ml)
                    </div>
                    <button
                      onClick={() => {
                        if (item.slot_number !== null) {
                          setSearchQuery(item.slot_number.toString());
                        }
                      }}
                      className="inline-flex items-center gap-1 text-xs font-bold text-blue-600 hover:text-blue-800 cursor-pointer"
                    >
                      Refill Slot {item.slot_number ?? "Unassigned"} <ArrowRight className="w-3 h-3" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* OVERRIDE WARNING CONFIRMATION MODAL */}
      {overrideModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-5 border-2 border-amber-400 animate-in fade-in zoom-in duration-150">
            <div className="flex items-start gap-4">
              <div className="w-12 h-12 rounded-full bg-amber-100 flex items-center justify-center shrink-0">
                <AlertTriangle className="w-6 h-6 text-amber-600" />
              </div>
              <div className="space-y-1">
                <h3 className="text-lg font-black text-slate-900">
                  Override Slot {overrideModal.slot_number} Configuration?
                </h3>
                <p className="text-xs text-slate-600">
                  You are about to reconfigure an existing slot. This will overwrite stored volume and accord mapping in the system database.
                </p>
              </div>
            </div>

            {/* Configuration Difference Box */}
            <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 space-y-3 text-xs">
              <div className="flex justify-between items-center border-b border-slate-200 pb-2">
                <span className="font-bold text-slate-500">CURRENT CONFIG:</span>
                <span className="font-bold text-red-600">
                  {overrideModal.current_accord_name} ({overrideModal.current_volume_ml}ml)
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="font-bold text-slate-500">NEW PROPOSED CONFIG:</span>
                <span className="font-black text-emerald-600">
                  {overrideModal.proposed_accord_name} ({overrideModal.proposed_volume_ml}ml)
                </span>
              </div>
            </div>

            {/* Modal Buttons */}
            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                onClick={() => setOverrideModal(null)}
                className="px-4 py-2 bg-slate-200 hover:bg-slate-300 text-slate-800 font-bold text-xs rounded-lg cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmOverride}
                className="px-5 py-2 bg-amber-600 hover:bg-amber-700 text-white font-black text-xs rounded-lg shadow-md cursor-pointer"
              >
                Confirm & Overwrite Configuration
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
