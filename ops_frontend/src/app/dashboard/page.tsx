"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { API_BASE_URL } from "@/lib/api";
import DispenserConfigView from "./DispenserConfigView";
import AccordDispenseModal from "./AccordDispenseModal";
import EthanolDispenseModal from "./EthanolDispenseModal";

interface UserProfile {


  id: string;
  username: string;
  full_name: string;
  role_code: "OPS_MAKER" | "OPS_CHECKER" | "OPS_ADMIN";
  email_or_phone?: string;
}

interface QueueInfo {
  stage_code: number;
  stage_name: string;
  action_button_label: string;
  queue_size: number;
}

interface ProductionItemUnit {
  work_order_item_id: string;
  source_order_item_id: string;
  oid: string;
  combo_name: string;
  size: string;
  unit_index: number;
  total_qty: number;
  price: number;
  current_stage_code: number;
  current_stage_name: string;
  action_button_label: string;
  is_completed: boolean;
  is_held?: boolean;
  hold_reason?: string;
  can_initiate?: boolean;
  disabled_reason?: string;
  freeze_remaining_seconds?: number;
  is_maturation_complete?: boolean;
}

interface ProductionWorkOrder {
  work_order_id: string;
  work_order_number: string;
  order_id: string;
  status: string;
  priority: number;
  total_units_count: number;
  completed_units_count: number;
  created_at: string;
  customer_order_created_at?: string;
  items: ProductionItemUnit[];
}

interface OpsUser {
  id: string;
  username: string;
  full_name: string;
  role_code: string;
  is_active: boolean;
  email_or_phone?: string;
  created_at: string;
}

interface ConfirmationTarget {
  unitId: string;
  oid: string;
  stepCode: number;
  stepName: string;
  actionLabel: string;
}

const ALL_STEPS = [
  { code: 1, label: "1. OID Label", button: "Initiate OID Label Print" },
  { code: 2, label: "2. Fill Ethanol", button: "Initiate Ethanol Filling" },
  { code: 3, label: "3. Fill Accords", button: "Initiate Accord Filling" },
  { code: 4, label: "4. Seal Bottle", button: "Initiate Sealing" },
  { code: 5, label: "5. Stir Bottle", button: "Initiate Stirring" },
  { code: 6, label: "6. Freeze", button: "Initiate Freezing" },
  { code: 7, label: "7. Pack", button: "Initiate Packing" },
  { code: 8, label: "8. Print Label", button: "Initiate Shipping Label Print" },
  { code: 9, label: "9. Ship", button: "Initiate Dispatch & Shipping" },
];

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"assembly" | "dispenser">("assembly");


  // Production State
  const [queues, setQueues] = useState<Record<number, QueueInfo>>({});
  const [groupedOrders, setGroupedOrders] = useState<ProductionWorkOrder[]>([]);
  const [loadingProd, setLoadingProd] = useState(false);
  const [actionMsg, setActionMsg] = useState<{ text: string; type: "success" | "error" } | null>(null);
  const [advancingId, setAdvancingId] = useState<string | null>(null);

  // Modal Initiation Confirmation State
  const [confirmTarget, setConfirmTarget] = useState<ConfirmationTarget | null>(null);

  // Accord Dispense Modal State (Step 2)
  const [accordModalData, setAccordModalData] = useState<{
    unitId: string;
    oid: string;
    precheck: any;
  } | null>(null);

  // Ethanol Dispense Modal State (Step 3)
  const [ethanolModalData, setEthanolModalData] = useState<{
    unitId: string;
    oid: string;
    comboName?: string;
  } | null>(null);


  // Admin User Management State
  const [allUsers, setAllUsers] = useState<OpsUser[]>([]);
  const [fetchingUsers, setFetchingUsers] = useState(false);
  const [userMsg, setUserMsg] = useState<{ text: string; type: "success" | "error" } | null>(null);

  // Create User Form State
  const [newUsername, setNewUsername] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [newFullName, setNewFullName] = useState("");
  const [newRole, setNewRole] = useState("OPS_MAKER");
  const [creatingUser, setCreatingUser] = useState(false);

  const token = typeof window !== "undefined" ? localStorage.getItem("ops_token") : null;

  useEffect(() => {
    const storedUser = localStorage.getItem("ops_user");

    if (!token || !storedUser) {
      router.push("/login");
      return;
    }

    try {
      const parsedUser = JSON.parse(storedUser);
      setUser(parsedUser);
      fetchProductionData(token, true); // First load
      if (parsedUser.role_code === "OPS_ADMIN") {
        fetchUsersList(token);
      }
    } catch {
      router.push("/login");
    } finally {
      setLoading(false);
    }
  }, [router]);

  // Silent Background Fetching (No Full Page Component Unmounting)
  const fetchProductionData = async (authToken: string, showInitialLoading: boolean = false) => {
    if (showInitialLoading) setLoadingProd(true);
    try {
      // 1. Fetch queues
      const queueRes = await fetch(`${API_BASE_URL}/api/ops/production/queues`, {
        headers: { Authorization: `Bearer ${authToken}` },
      });
      if (queueRes.ok) {
        const qData = await queueRes.json();
        setQueues(qData);
      }

      // 2. Fetch grouped orders
      const ordersRes = await fetch(`${API_BASE_URL}/api/ops/production/grouped-orders`, {
        headers: { Authorization: `Bearer ${authToken}` },
      });
      if (ordersRes.ok) {
        const oData = await ordersRes.json();
        setGroupedOrders(oData);
      }
    } catch (err) {
      console.error("Error fetching production data:", err);
    } finally {
      if (showInitialLoading) setLoadingProd(false);
    }
  };

  // 1-Second Interval Ticker to count down freezing bottles and trigger real-time dynamic re-sorting
  useEffect(() => {
    const timer = setInterval(() => {
      setGroupedOrders((prevOrders) => {
        let hasChanges = false;
        const updated = prevOrders.map((order) => {
          let orderChanged = false;
          const updatedItems = order.items.map((item) => {
            if (
              item.current_stage_code === 6 &&
              typeof item.freeze_remaining_seconds === "number" &&
              item.freeze_remaining_seconds > 0
            ) {
              const newSeconds = item.freeze_remaining_seconds - 1;
              hasChanges = true;
              orderChanged = true;
              return {
                ...item,
                freeze_remaining_seconds: newSeconds,
                is_maturation_complete: newSeconds <= 0,
                can_initiate: newSeconds <= 0 ? true : item.can_initiate,
                disabled_reason: newSeconds <= 0 ? "" : item.disabled_reason,
              };
            }
            return item;
          });
          return orderChanged ? { ...order, items: updatedItems } : order;
        });
        return hasChanges ? updated : prevOrders;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  // Dynamic Priority Categorization (Points 2, 3, 4)
  const getWorkOrderPriorityRank = (order: ProductionWorkOrder): number => {
    const isCompleted = order.completed_units_count >= order.total_units_count || order.status === "completed";
    if (isCompleted) return 5; // Bottom Tier: Completed orders

    // Tier 1 (HIGHEST / TOP OF UI): Ready for post-processing or in post-processing (Steps 7, 8, 9, or Step 6 matured)
    const hasPostProcessingReady = order.items.some(
      (item) =>
        item.current_stage_code >= 7 ||
        (item.current_stage_code === 6 && (item.is_maturation_complete || (item.freeze_remaining_seconds ?? 0) <= 0))
    );
    if (hasPostProcessingReady) return 1;

    // Tier 2: Active Liquid Line (Steps 2 to 5: Ethanol, Accords, Sealing, Mixing)
    const hasActiveLiquid = order.items.some(
      (item) => item.current_stage_code >= 2 && item.current_stage_code <= 5
    );
    if (hasActiveLiquid) return 2;

    // Tier 3: Fresh Pending Orders waiting at Step 1 (OID Label)
    const isFreshOrder = order.items.every((item) => item.current_stage_code === 1);
    if (isFreshOrder) return 3;

    // Tier 4: Actively Freezing inside freezer (Step 6 with countdown > 0s)
    const isFreezing = order.items.some(
      (item) => item.current_stage_code === 6 && (item.freeze_remaining_seconds ?? 0) > 0
    );
    if (isFreezing) return 4;

    return 3;
  };

  // Dynamically sorted orders based on priority rules and customer order placement time FIFO
  const sortedOrders = [...groupedOrders].sort((a, b) => {
    const rankA = getWorkOrderPriorityRank(a);
    const rankB = getWorkOrderPriorityRank(b);
    if (rankA !== rankB) return rankA - rankB;

    // Within same rank, sort FIFO by customer order placement timestamp (oldest customer order first)
    const timeA = new Date(a.customer_order_created_at || a.created_at || 0).getTime();
    const timeB = new Date(b.customer_order_created_at || b.created_at || 0).getTime();
    return timeA - timeB;
  });

  const handleConvertPaidOrders = async () => {
    if (!token) return;
    setActionMsg(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/ops/production/convert`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to convert orders");

      setActionMsg({
        text: `Converted ${data.converted_orders_count} new order(s) to production!`,
        type: "success",
      });
      fetchProductionData(token, false);
    } catch (err: any) {
      setActionMsg({ text: err.message || "Conversion failed", type: "error" });
    }
  };

  // Step 1: Open Initiation Confirmation Modal when worker clicks step button
  const triggerStepConfirmation = async (unit: ProductionItemUnit, step: { code: number; label: string; button: string }) => {
    if (unit.can_initiate === false) {
      setActionMsg({
        text: `⚠️ Cannot Initiate Step ${step.code}: ${unit.disabled_reason || "Validation Lock"}`,
        type: "error"
      });
      return;
    }

    // SPECIAL INTERCEPT FOR STEP 2: FILL ETHANOL (Opens Automated Ethanol Station)
    if (step.code === 2) {
      setActionMsg(null);
      setEthanolModalData({
        unitId: unit.work_order_item_id,
        oid: unit.oid || "OID-ASSIGNED",
        comboName: unit.combo_name,
      });
      return;
    }

    // SPECIAL INTERCEPT FOR STEP 3: FILL ACCORDS (Runs Machine Pre-Check Guard)
    if (step.code === 3) {
      setActionMsg(null);
      try {
        const res = await fetch(`${API_BASE_URL}/api/v1/ops/dispenser/precheck`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ work_order_item_id: unit.work_order_item_id }),
        });
        const precheckData = await res.json();

        setAccordModalData({
          unitId: unit.work_order_item_id,
          oid: unit.oid || "OID-ASSIGNED",
          precheck: precheckData,
        });
        return;
      } catch (err: any) {
        setActionMsg({ text: "Failed to connect to Dispenser Pre-Check Guard API", type: "error" });
        return;
      }
    }

    setConfirmTarget({
      unitId: unit.work_order_item_id,
      oid: unit.oid || "OID-ASSIGNED",
      stepCode: step.code,
      stepName: step.label,
      actionLabel: step.button,
    });
  };

  // Dev / Testing Bypass: Fast-forward directly to Step 2 for Ethanol Testing
  const handleTestBypassToEthanol = async (unit: ProductionItemUnit) => {
    if (!token) return;
    setActionMsg(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/v1/ops/ethanol/test-bypass/${unit.work_order_item_id}`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to bypass to Step 2");

      setActionMsg({
        text: `⚡ [TEST BYPASS] Bottle [${data.oid || unit.oid}] jumped directly to Step 2 (Ethanol Filling) for testing!`,
        type: "success",
      });

      // In-place local state mutation
      setGroupedOrders((prevOrders) =>
        prevOrders.map((order) => {
          const hasItem = order.items.some((u) => u.work_order_item_id === unit.work_order_item_id);
          if (!hasItem) return order;

          const updatedItems = order.items.map((u) => {
            if (u.work_order_item_id === unit.work_order_item_id) {
              return {
                ...u,
                current_stage_code: 2,
                current_stage_name: "Ethanol Filling",
                action_button_label: "Fill Ethanol",
                can_initiate: true,
                disabled_reason: "",
              };
            }
            return u;
          });
          return { ...order, items: updatedItems };
        })
      );
    } catch (err: any) {
      setActionMsg({ text: err.message || "Failed to bypass to Step 2", type: "error" });
    }
  };

  // Step 2: Execute Stage Initiation & In-Place Dynamic State Update (No Scroll Jump)
  const handleConfirmAdvanceStage = async () => {
    if (!token || !confirmTarget) return;
    const targetId = confirmTarget.unitId;
    const targetOid = confirmTarget.oid;
    
    setConfirmTarget(null);
    setAdvancingId(targetId);
    setActionMsg(null);

    try {
      const res = await fetch(`${API_BASE_URL}/api/ops/production/items/${targetId}/advance`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to initiate stage");

      setActionMsg({
        text: `🚀 Step Process Initiated for [${data.oid || targetOid}]! Current Stage: ${data.current_stage_name}`,
        type: "success",
      });

      // IN-PLACE LOCAL REACT STATE MUTATION (Preserves Scroll Position 100%)
      setGroupedOrders((prevOrders) =>
        prevOrders.map((order) => {
          const hasItem = order.items.some((u) => u.work_order_item_id === targetId);
          if (!hasItem) return order;

          const updatedItems = order.items.map((u) => {
            if (u.work_order_item_id === targetId) {
              return {
                ...u,
                current_stage_code: data.current_stage_code,
                current_stage_name: data.current_stage_name,
                action_button_label: data.action_button_label,
                is_completed: data.current_stage_code >= 9,
              };
            }
            return u;
          });

          const completedCount = updatedItems.filter((i) => i.current_stage_code >= 9).length;
          return {
            ...order,
            completed_units_count: completedCount,
            status: completedCount >= order.total_units_count ? "completed" : order.status,
            items: updatedItems,
          };
        })
      );

      // Silent background fetch to sync validation gates & queue counters without scroll jump
      fetchProductionData(token, false);

    } catch (err: any) {
      setActionMsg({ text: err.message || "Failed to initiate step process", type: "error" });
    } finally {
      setAdvancingId(null);
    }
  };

  const fetchUsersList = async (authToken: string) => {
    setFetchingUsers(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/ops/users`, {
        headers: { Authorization: `Bearer ${authToken}` },
      });
      if (res.ok) {
        const data = await res.json();
        setAllUsers(data);
      }
    } catch (err) {
      console.error("Error loading users list:", err);
    } finally {
      setFetchingUsers(false);
    }
  };

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setUserMsg(null);
    setCreatingUser(true);

    try {
      const res = await fetch(`${API_BASE_URL}/api/ops/users`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          username: newUsername,
          password: newPassword,
          full_name: newFullName,
          role_code: newRole,
        }),
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to create user");

      setUserMsg({ text: `User '${data.username}' created successfully!`, type: "success" });
      setNewUsername("");
      setNewPassword("");
      setNewFullName("");
      setNewRole("OPS_MAKER");
      fetchUsersList(token);
    } catch (err: any) {
      setUserMsg({ text: err.message || "Failed to create user", type: "error" });
    } finally {
      setCreatingUser(false);
    }
  };

  const handleToggleStatus = async (targetUser: OpsUser) => {
    if (!token) return;
    setUserMsg(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/ops/users/${targetUser.id}/status`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ is_active: !targetUser.is_active }),
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Action failed");

      setUserMsg({
        text: `User '${targetUser.username}' is now ${data.is_active ? "Active" : "Suspended"}.`,
        type: "success",
      });
      fetchUsersList(token);
    } catch (err: any) {
      setUserMsg({ text: err.message || "Action failed", type: "error" });
    }
  };

  const handleChangeRole = async (targetUser: OpsUser, newRoleCode: string) => {
    if (!token) return;
    setUserMsg(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/ops/users/${targetUser.id}/role`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ role_code: newRoleCode }),
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to update role");

      setUserMsg({
        text: `Updated role for '${targetUser.username}' to ${newRoleCode}.`,
        type: "success",
      });
      fetchUsersList(token);
    } catch (err: any) {
      setUserMsg({ text: err.message || "Failed to update role", type: "error" });
    }
  };

  const handleDeleteUser = async (targetUser: OpsUser) => {
    if (!token) return;
    if (!confirm(`Are you sure you want to delete user '${targetUser.username}'?`)) return;
    setUserMsg(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/ops/users/${targetUser.id}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to delete user");

      setUserMsg({ text: `User '${targetUser.username}' deleted successfully.`, type: "success" });
      fetchUsersList(token);
    } catch (err: any) {
      setUserMsg({ text: err.message || "Failed to delete user", type: "error" });
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("ops_token");
    localStorage.removeItem("ops_user");
    router.push("/login");
  };

  if (loading || !user) {
    return (
      <div className="min-h-screen bg-slate-100 flex justify-center items-center text-slate-600 font-bold">
        Loading Assembly Line...
      </div>
    );
  }

  const getRoleLabel = (role: string) => {
    switch (role) {
      case "OPS_MAKER":
        return { title: "Floor Worker", bg: "bg-amber-100 border-amber-300 text-amber-900" };
      case "OPS_CHECKER":
        return { title: "Supervisor", bg: "bg-emerald-100 border-emerald-300 text-emerald-900" };
      case "OPS_ADMIN":
        return { title: "Ops Admin", bg: "bg-blue-100 border-blue-300 text-blue-900" };
      default:
        return { title: role, bg: "bg-slate-100 border-slate-300 text-slate-900" };
    }
  };

  const roleInfo = getRoleLabel(user.role_code);

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900 flex flex-col relative">
      {/* Simple Header */}
      <header className="bg-white border-b border-slate-300 px-6 py-4">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="text-xl font-extrabold text-slate-900">
              Factory Ops Dashboard
            </h1>
            <p className="text-xs text-slate-600">
              Logged in: <strong>{user.full_name}</strong> (@{user.username})
            </p>
          </div>

          {/* Navigation Tabs */}
          <div className="flex items-center bg-slate-100 p-1.5 rounded-xl border border-slate-300 gap-1">
            <button
              onClick={() => setActiveTab("assembly")}
              className={`px-4 py-2 text-xs font-black rounded-lg transition-all cursor-pointer ${
                activeTab === "assembly"
                  ? "bg-blue-600 text-white shadow-sm"
                  : "text-slate-700 hover:text-slate-900 hover:bg-slate-200"
              }`}
            >
              🏭 Assembly Line Station
            </button>

            <button
              onClick={() => setActiveTab("dispenser")}
              className={`px-4 py-2 text-xs font-black rounded-lg transition-all cursor-pointer ${
                activeTab === "dispenser"
                  ? "bg-amber-500 text-slate-950 shadow-sm"
                  : "text-slate-700 hover:text-slate-900 hover:bg-slate-200"
              }`}
            >
              ⚙️ Dispenser Carousel Machine Config
            </button>
          </div>

          <div className="flex items-center gap-3">
            <span className={`px-3 py-1.5 rounded border text-xs font-bold ${roleInfo.bg}`}>
              {roleInfo.title}
            </span>

            <button
              onClick={handleLogout}
              className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white font-bold text-sm rounded shadow cursor-pointer"
            >
              LOG OUT
            </button>
          </div>
        </div>
      </header>

      {/* Initiation Confirmation Modal Pop-Up */}
      {confirmTarget && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs flex justify-center items-center p-4 z-50">
          <div className="bg-white border-4 border-blue-500 rounded-2xl p-6 max-w-lg w-full shadow-2xl space-y-5 animate-in fade-in zoom-in duration-150">
            <div className="text-center space-y-2">
              <div className="inline-block px-3 py-1 bg-blue-100 border border-blue-300 text-blue-950 text-xs font-black rounded-full uppercase tracking-wider">
                ⚡ INITIATE STEP PROCESS
              </div>
              <h3 className="text-xl font-black text-slate-900">
                Are you sure you want to INITIATE this process?
              </h3>
            </div>

            <div className="bg-slate-50 border border-slate-300 rounded-lg p-4 space-y-2 text-sm">
              <div className="flex justify-between border-b border-slate-200 pb-1.5">
                <span className="text-slate-500 font-bold">Bottle OID:</span>
                <span className="font-mono font-black text-purple-900">{confirmTarget.oid}</span>
              </div>

              <div className="flex justify-between border-b border-slate-200 pb-1.5">
                <span className="text-slate-500 font-bold">Process Trigger:</span>
                <span className="font-extrabold text-blue-900">{confirmTarget.actionLabel}</span>
              </div>

              <div className="flex justify-between">
                <span className="text-slate-500 font-bold">Step Code:</span>
                <span className="font-bold text-slate-900">Step {confirmTarget.stepCode}</span>
              </div>
            </div>

            <p className="text-xs text-center text-slate-600 font-semibold">
              Clicking Initiate will trigger the automated/manual process for this bottle.
            </p>

            <div className="grid grid-cols-2 gap-3 pt-2">
              <button
                onClick={() => setConfirmTarget(null)}
                className="py-3 bg-slate-200 hover:bg-slate-300 text-slate-800 font-bold text-sm rounded-xl cursor-pointer"
              >
                Cancel
              </button>

              <button
                onClick={handleConfirmAdvanceStage}
                className="py-3 bg-blue-600 hover:bg-blue-700 text-white font-extrabold text-sm rounded-xl shadow-lg cursor-pointer transition-transform active:scale-95"
              >
                🚀 INITIATE PROCESS
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Ethanol Dispensing Progress Modal (Step 2) */}
      {ethanolModalData && (
        <EthanolDispenseModal
          unitId={ethanolModalData.unitId}
          oid={ethanolModalData.oid}
          comboName={ethanolModalData.comboName}
          defaultMl={30.0}
          onClose={() => setEthanolModalData(null)}
          onDispenseSuccess={async () => {
            if (!token) return;
            try {
              const res = await fetch(`${API_BASE_URL}/api/ops/production/items/${ethanolModalData.unitId}/advance`, {
                method: "POST",
                headers: { Authorization: `Bearer ${token}` },
              });
              const data = await res.json();
              if (res.ok) {
                setActionMsg({
                  text: `🚀 Ethanol Dispensing Complete for [${data.oid || ethanolModalData.oid}]! Advanced to Step 3: ${data.current_stage_name}`,
                  type: "success",
                });
                fetchProductionData(token, false);
              }
            } catch (err) {
              console.error("Error advancing stage after ethanol dispense:", err);
            }
          }}
        />
      )}

      {/* Accord Dispensing Pre-Check & Progress Modal (Step 3) */}
      {accordModalData && (
        <AccordDispenseModal
          unitId={accordModalData.unitId}
          oid={accordModalData.oid}
          precheck={accordModalData.precheck}
          onClose={() => setAccordModalData(null)}
          onRedirectToConfig={(slotNumber) => {
            setAccordModalData(null);
            setActiveTab("dispenser");
          }}
          onDispenseSuccess={async () => {
            // Trigger Stage Advancement for Step 3 -> Step 4 (Sealing)
            if (!token) return;
            try {
              const res = await fetch(`${API_BASE_URL}/api/ops/production/items/${accordModalData.unitId}/advance`, {
                method: "POST",
                headers: { Authorization: `Bearer ${token}` },
              });
              const data = await res.json();
              if (res.ok) {
                setActionMsg({
                  text: `🚀 Accord Dispensing Complete for [${data.oid || accordModalData.oid}]! Advanced to Step 4: ${data.current_stage_name}`,
                  type: "success",
                });
                fetchProductionData(token, false);
              }
            } catch (err) {
              console.error("Error advancing stage after accord dispense:", err);
            }
          }}
        />
      )}

      {/* Main Content */}
      <main className="max-w-7xl w-full mx-auto p-6 space-y-6">


        {/* Global Feedback Banner */}
        {actionMsg && (
          <div
            className={`p-4 rounded-lg border text-base font-bold text-center shadow ${
              actionMsg.type === "success"
                ? "bg-emerald-100 border-emerald-400 text-emerald-950"
                : "bg-red-100 border-red-400 text-red-950"
            }`}
          >
            {actionMsg.text}
          </div>
        )}

        {/* CONDITIONALLY RENDER VIEW BASED ON ACTIVE TAB */}
        {activeTab === "dispenser" ? (
          <DispenserConfigView token={token || undefined} />
        ) : (
          <>


        {/* Live Stage Queues Header Bar (Steps 1 to 8) */}
        <div className="bg-white border border-slate-300 rounded-lg p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between border-b border-slate-200 pb-2">
            <h2 className="text-sm font-extrabold text-slate-800 uppercase tracking-wide">
              Assembly Line Live Stage Queues
            </h2>
            <button
              onClick={() => fetchProductionData(token!, false)}
              className="text-xs bg-slate-200 hover:bg-slate-300 text-slate-800 font-bold px-3 py-1.5 rounded cursor-pointer"
            >
              Refresh
            </button>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-2">
            {ALL_STEPS.slice(0, 8).map((step) => {
              const q = queues[step.code];
              const size = q ? q.queue_size : 0;
              return (
                <div
                  key={step.code}
                  className={`p-3 rounded-lg border text-center ${
                    size > 0 ? "bg-amber-100 border-amber-300 text-amber-950" : "bg-slate-50 border-slate-200 text-slate-600"
                  }`}
                >
                  <div className="text-[11px] font-bold uppercase">Step {step.code}</div>
                  <div className="text-2xl font-black">{size}</div>
                  <div className="text-[10px] font-bold truncate mt-0.5">{step.label.replace(`${step.code}. `, "")}</div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Grouped Production Section Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between bg-white border border-slate-300 p-4 rounded-lg shadow-sm gap-3">
          <div>
            <h2 className="text-lg font-extrabold text-slate-900">
              Work Orders & Bottle Processing
            </h2>
            <p className="text-xs text-slate-600">
              Click the highlighted button for each bottle unit to initiate that step process.
            </p>
          </div>

          <button
            onClick={handleConvertPaidOrders}
            className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-sm rounded shadow cursor-pointer"
          >
            + Load New Paid Orders
          </button>
        </div>

        {/* Grouped Orders List */}
        {loadingProd ? (
          <div className="bg-white border border-slate-300 p-8 rounded-lg text-slate-600 text-center font-bold text-base">
            Loading bottle units...
          </div>
        ) : sortedOrders.length === 0 ? (
          <div className="bg-white border border-slate-300 p-10 rounded-lg text-center space-y-3">
            <div className="text-xl font-bold text-slate-800">No Bottle Units Waiting</div>
            <p className="text-sm text-slate-500 max-w-md mx-auto">
              Click <strong>"+ Load New Paid Orders"</strong> to pull new paid orders into the assembly line.
            </p>
          </div>
        ) : (
          <div className="space-y-6">
            {sortedOrders.map((order) => {
              const priorityRank = getWorkOrderPriorityRank(order);

              return (
              <div
                key={order.work_order_id}
                className={`bg-white border-2 rounded-xl p-5 shadow-sm space-y-4 transition-all duration-300 ${
                  priorityRank === 1
                    ? "border-emerald-500 ring-2 ring-emerald-200"
                    : priorityRank === 4
                    ? "border-cyan-400"
                    : "border-slate-300"
                }`}
              >
                
                {/* Order Header */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b-2 border-slate-200 pb-3 gap-2">
                  <div className="flex flex-wrap items-center gap-2 sm:gap-3">
                    <span className="text-base font-black bg-blue-600 text-white px-3 py-1 rounded shadow-sm font-mono">
                      WORK ORDER: {order.work_order_number || "WO-1001"}
                    </span>

                    {/* Dynamic Order Priority Badges */}
                    {priorityRank === 1 && (
                      <span className="px-2.5 py-1 rounded text-xs font-black bg-emerald-600 text-white shadow-sm flex items-center gap-1 animate-pulse">
                        📦 READY FOR POST-PROCESSING (PACK & SHIP)
                      </span>
                    )}
                    {priorityRank === 2 && (
                      <span className="px-2.5 py-1 rounded text-xs font-black bg-blue-100 text-blue-900 border border-blue-300 flex items-center gap-1">
                        ⚡ ACTIVE IN LIQUID LINE
                      </span>
                    )}
                    {priorityRank === 4 && (
                      <span className="px-2.5 py-1 rounded text-xs font-black bg-cyan-100 text-cyan-900 border border-cyan-300 flex items-center gap-1">
                        ❄️ FREEZING MATURATION
                      </span>
                    )}
                    {priorityRank === 3 && (
                      <span className="px-2.5 py-1 rounded text-xs font-bold bg-slate-100 text-slate-700 border border-slate-300 flex items-center gap-1">
                        ⏳ PENDING FRESH ORDER
                      </span>
                    )}

                    <span className="text-xs font-bold text-slate-600">
                      Total Bottles: {order.total_units_count}
                    </span>

                    <span className="text-xs font-semibold text-slate-600 bg-slate-100 border border-slate-200 px-2 py-0.5 rounded">
                      🕒 Customer Order:{" "}
                      <strong>
                        {order.customer_order_created_at
                          ? new Date(order.customer_order_created_at).toLocaleString()
                          : order.created_at
                          ? new Date(order.created_at).toLocaleString()
                          : "N/A"}
                      </strong>
                    </span>
                  </div>

                  <div className="flex items-center gap-3">
                    <span className="text-xs font-bold text-slate-700">
                      Progress: {order.completed_units_count} / {order.total_units_count} Completed
                    </span>

                    <span
                      className={`px-3 py-1 rounded text-xs font-bold border uppercase ${
                        order.status === "completed"
                          ? "bg-emerald-100 text-emerald-900 border-emerald-400"
                          : "bg-amber-100 text-amber-900 border-amber-400"
                      }`}
                    >
                      {order.status}
                    </span>
                  </div>
                </div>

                {/* Bottle Units List */}
                <div className="space-y-4">
                  {order.items.map((unit) => (
                    <div
                      key={unit.work_order_item_id}
                      className="p-4 border-2 border-slate-200 rounded-lg bg-slate-50 space-y-3"
                    >
                      {/* Bottle Unit Title & Barcode OID */}
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-200 pb-2">
                        <div className="flex items-center gap-3">
                          <span className="text-sm font-black bg-purple-700 text-white px-3 py-1 rounded font-mono shadow-sm">
                            {unit.oid || "OID-ASSIGNED"}
                          </span>
                          <span className="text-xs font-bold bg-amber-100 text-amber-900 border border-amber-300 px-2.5 py-0.5 rounded">
                            Bottle {unit.unit_index} of {unit.total_qty}
                          </span>
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          {!unit.is_completed && unit.current_stage_code < 2 && (
                            <button
                              onClick={() => handleTestBypassToEthanol(unit)}
                              className="text-[11px] font-bold bg-indigo-100 hover:bg-indigo-200 text-indigo-900 border border-indigo-300 px-2.5 py-1 rounded shadow-xs flex items-center gap-1 cursor-pointer transition-transform active:scale-95"
                              title="[DEV TESTING ONLY] Bypass & jump directly to Step 2 for Ethanol Testing"
                            >
                              🧪 <span>Bypass to Step 2 (Test Ethanol)</span>
                            </button>
                          )}

                          {/* Freezer Maturation Status / Countdown Badge */}
                          {unit.current_stage_code === 6 && (
                            typeof unit.freeze_remaining_seconds === "number" && unit.freeze_remaining_seconds > 0 ? (
                              <span className="text-xs font-black text-cyan-950 bg-cyan-100 border border-cyan-300 px-2.5 py-1 rounded-full flex items-center gap-1 animate-pulse">
                                ❄️ Maturing: {unit.freeze_remaining_seconds}s remaining...
                              </span>
                            ) : (
                              <span className="text-xs font-black text-emerald-950 bg-emerald-100 border border-emerald-400 px-2.5 py-1 rounded-full flex items-center gap-1">
                                ✨ Maturation Complete — Ready for Step 7 (Packing)!
                              </span>
                            )
                          )}

                          {unit.is_completed ? (
                            <span className="px-3 py-1 bg-emerald-600 text-white font-bold text-xs rounded">
                              ✓ STEP 9 COMPLETE (SHIPPED)
                            </span>
                          ) : (
                            <span className="text-xs font-bold text-blue-900 bg-blue-100 border border-blue-300 px-2.5 py-1 rounded">
                              Current Stage: Code {unit.current_stage_code} ({unit.current_stage_name})
                            </span>
                          )}
                        </div>
                      </div>

                      {/* Lockout Warning Banner if can_initiate == false */}
                      {unit.can_initiate === false && !unit.is_completed && (
                        <div className="p-2.5 bg-red-100 border border-red-300 text-red-950 rounded text-xs font-extrabold flex items-center gap-2">
                          <span>⛔ STEP {unit.current_stage_code} LOCKED:</span>
                          <span>{unit.disabled_reason}</span>
                        </div>
                      )}

                      {/* Visual 9-Step Line / Buttons Bar */}
                      <div className="grid grid-cols-3 sm:grid-cols-9 gap-1.5 pt-1">
                        {ALL_STEPS.map((step) => {
                          const isDone = unit.current_stage_code > step.code;
                          const isCurrent = unit.current_stage_code === step.code;
                          const isDisabledStep = isCurrent && unit.can_initiate === false;

                          if (isDone) {
                            return (
                              <div
                                key={step.code}
                                className="p-2 rounded bg-emerald-100 border border-emerald-400 text-emerald-900 text-center font-bold text-[11px]"
                              >
                                <div>Step {step.code}</div>
                                <div className="text-[10px]">✓ Done</div>
                              </div>
                            );
                          }

                          if (isCurrent && !unit.is_completed) {
                            if (isDisabledStep) {
                              return (
                                <button
                                  key={step.code}
                                  disabled
                                  className="p-2 rounded bg-slate-300 text-slate-600 border border-slate-400 text-center font-bold text-xs cursor-not-allowed opacity-70"
                                  title={unit.disabled_reason}
                                >
                                  <div className="text-[10px] uppercase font-bold">Step {step.code} (LOCKED)</div>
                                  <div className="text-[11px] mt-0.5">🔒 Disabled</div>
                                </button>
                              );
                            }

                            return (
                              <button
                                key={step.code}
                                onClick={() => triggerStepConfirmation(unit, step)}
                                disabled={advancingId === unit.work_order_item_id}
                                className="p-2 rounded bg-blue-600 hover:bg-blue-700 text-white border-2 border-blue-800 text-center font-black text-xs shadow-md cursor-pointer disabled:opacity-50 transition-all hover:scale-102 col-span-1 sm:col-span-1"
                              >
                                <div className="text-[10px] uppercase font-bold text-blue-100">Step {step.code} (INITIATE)</div>
                                <div className="text-xs mt-0.5">🚀 {step.button} →</div>
                              </button>
                            );
                          }

                          return (
                            <div
                              key={step.code}
                              className="p-2 rounded bg-slate-200 border border-slate-300 text-slate-500 text-center font-semibold text-[11px]"
                            >
                              <div>Step {step.code}</div>
                              <div className="text-[10px] truncate">{step.label.replace(`${step.code}. `, "")}</div>
                            </div>
                          );
                        })}
                      </div>

                    </div>
                  ))}
                </div>

              </div>
            );
          })}
          </div>
        )}

        {/* Role View: Admin User Management Section */}
        {user.role_code === "OPS_ADMIN" && (
          <div className="space-y-6 mt-10 border-t border-slate-300 pt-8">
            <h2 className="text-xl font-bold text-slate-900">
              Operations Admin Portal & User Management
            </h2>

            {userMsg && (
              <div
                className={`p-4 rounded border text-sm font-bold ${
                  userMsg.type === "success"
                    ? "bg-emerald-50 border-emerald-300 text-emerald-900"
                    : "bg-red-50 border-red-300 text-red-900"
                }`}
              >
                {userMsg.text}
              </div>
            )}

            {/* Create New User Section */}
            <div className="bg-white border border-slate-300 rounded-lg p-6 shadow-sm space-y-4">
              <h3 className="text-base font-bold text-slate-900 border-b border-slate-200 pb-2">
                Add New Worker / Supervisor Account
              </h3>

              <form onSubmit={handleCreateUser} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Username</label>
                  <input
                    type="text"
                    value={newUsername}
                    onChange={(e) => setNewUsername(e.target.value)}
                    placeholder="e.g. rahul_worker"
                    required
                    className="w-full px-3 py-2 bg-white border border-slate-400 rounded text-slate-900 text-sm"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Password</label>
                  <input
                    type="text"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="Enter password"
                    required
                    className="w-full px-3 py-2 bg-white border border-slate-400 rounded text-slate-900 text-sm"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Full Name</label>
                  <input
                    type="text"
                    value={newFullName}
                    onChange={(e) => setNewFullName(e.target.value)}
                    placeholder="e.g. Rahul Sharma"
                    required
                    className="w-full px-3 py-2 bg-white border border-slate-400 rounded text-slate-900 text-sm"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Assign Role</label>
                  <select
                    value={newRole}
                    onChange={(e) => setNewRole(e.target.value)}
                    className="w-full px-3 py-2 bg-white border border-slate-400 rounded text-slate-900 text-sm font-semibold"
                  >
                    <option value="OPS_MAKER">Floor Worker (Maker)</option>
                    <option value="OPS_CHECKER">Supervisor (Checker)</option>
                  </select>
                </div>

                <div className="flex items-end">
                  <button
                    type="submit"
                    disabled={creatingUser}
                    className="w-full py-2 px-4 bg-blue-600 hover:bg-blue-700 text-white font-bold text-sm rounded shadow cursor-pointer disabled:opacity-50"
                  >
                    {creatingUser ? "Saving..." : "+ ADD USER"}
                  </button>
                </div>
              </form>
            </div>

            {/* User List Table */}
            <div className="bg-white border border-slate-300 rounded-lg p-6 shadow-sm space-y-4">
              <div className="flex items-center justify-between border-b border-slate-200 pb-2">
                <h3 className="text-base font-bold text-slate-900">
                  User Role & Account Management ({allUsers.length} Users)
                </h3>
                <button
                  onClick={() => fetchUsersList(token!)}
                  className="text-xs bg-slate-200 hover:bg-slate-300 text-slate-800 font-bold px-3 py-1.5 rounded cursor-pointer"
                >
                  Refresh List
                </button>
              </div>

              {fetchingUsers ? (
                <div className="text-sm text-slate-500 py-4">Loading users...</div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm border-collapse">
                    <thead>
                      <tr className="bg-slate-100 border-b border-slate-300 text-slate-700 font-bold uppercase text-xs">
                        <th className="p-3">Username</th>
                        <th className="p-3">Full Name</th>
                        <th className="p-3">Role</th>
                        <th className="p-3">Status</th>
                        <th className="p-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200">
                      {allUsers.map((u) => (
                        <tr key={u.id} className="hover:bg-slate-50">
                          <td className="p-3 font-bold text-slate-900">{u.username}</td>
                          <td className="p-3 text-slate-700">{u.full_name}</td>

                          <td className="p-3">
                            {u.role_code === "OPS_ADMIN" ? (
                              <span className="px-2.5 py-1 bg-blue-100 border border-blue-300 text-blue-900 text-xs font-bold rounded">
                                Ops Admin (System)
                              </span>
                            ) : (
                              <select
                                value={u.role_code}
                                onChange={(e) => handleChangeRole(u, e.target.value)}
                                className="px-2 py-1 bg-white border border-slate-300 rounded text-xs font-semibold text-slate-800"
                              >
                                <option value="OPS_MAKER">Floor Worker (Maker)</option>
                                <option value="OPS_CHECKER">Supervisor (Checker)</option>
                              </select>
                            )}
                          </td>

                          <td className="p-3">
                            {u.is_active ? (
                              <span className="px-2 py-0.5 bg-emerald-100 text-emerald-800 border border-emerald-300 text-xs font-bold rounded">
                                ACTIVE
                              </span>
                            ) : (
                              <span className="px-2 py-0.5 bg-red-100 text-red-800 border border-red-300 text-xs font-bold rounded">
                                SUSPENDED
                              </span>
                            )}
                          </td>

                          <td className="p-3 text-right space-x-2">
                            <button
                              onClick={() => handleToggleStatus(u)}
                              disabled={u.id === user.id}
                              className={`px-2.5 py-1 text-xs font-bold rounded border cursor-pointer disabled:opacity-30 ${
                                u.is_active
                                  ? "bg-amber-50 hover:bg-amber-100 text-amber-800 border-amber-300"
                                  : "bg-emerald-50 hover:bg-emerald-100 text-emerald-800 border-emerald-300"
                              }`}
                            >
                              {u.is_active ? "Suspend" : "Reactivate"}
                            </button>

                            <button
                              onClick={() => handleDeleteUser(u)}
                              disabled={u.id === user.id}
                              className="px-2.5 py-1 bg-red-50 hover:bg-red-100 text-red-700 border border-red-300 text-xs font-bold rounded cursor-pointer disabled:opacity-30"
                            >
                              Delete
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

          </div>
        )}
        </>
        )}

      </main>

    </div>
  );
}
