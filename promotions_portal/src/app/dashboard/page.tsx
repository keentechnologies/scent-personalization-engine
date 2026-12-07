"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  archiveOpsCoupon,
  Coupon,
  createOpsCoupon,
  createOpsInfluencer,
  deleteOpsInfluencer,
  fetchOpsCoupons,
  fetchOpsInfluencers,
  Influencer,
  OpsApiError,
  restoreOpsCoupon,
  toggleOpsCoupon,
  toggleOpsInfluencer,
  updateOpsCoupon,
  updateOpsInfluencer,
} from "@/services/api/discounts";
import { PortalHeader, UserProfile } from "@/components/layout/PortalHeader";
import { KpiStrip } from "@/components/dashboard/KpiStrip";
import { CouponsTab } from "@/components/coupons/CouponsTab";
import { CouponFormModal } from "@/components/coupons/CouponFormModal";
import { AffiliatesTab } from "@/components/affiliates/AffiliatesTab";
import { AffiliateFormModal } from "@/components/affiliates/AffiliateFormModal";

const DEMO_COUPONS: Coupon[] = [
  {
    id: "c-1",
    code: "WELCOME10",
    description: "First purchase welcome discount",
    coupon_type: "generic",
    discount_type: "percentage",
    discount_value: 10,
    max_discount_cap: 300,
    min_order_value: 999,
    min_quantity: 1,
    per_user_limit: 1,
    usage_count: 85,
    total_usage_limit: 500,
    is_active: true,
    created_at: new Date().toISOString(),
  },
  {
    id: "c-2",
    code: "PRIYA20",
    description: "Influencer affiliate campaign for Priya Malik",
    coupon_type: "influencer",
    discount_type: "percentage",
    discount_value: 15,
    max_discount_cap: 500,
    min_order_value: 1200,
    min_quantity: 1,
    influencer_name: "Priya Malik",
    commission_type: "percentage",
    commission_value: 10,
    per_user_limit: 1,
    usage_count: 24,
    is_active: true,
    created_at: new Date().toISOString(),
  },
  {
    id: "c-3",
    code: "FLAT300",
    description: "Weekend promo",
    coupon_type: "generic",
    discount_type: "flat",
    discount_value: 300,
    min_order_value: 1500,
    min_quantity: 1,
    per_user_limit: 1,
    usage_count: 42,
    total_usage_limit: 200,
    is_active: true,
    created_at: new Date().toISOString(),
  },
];

const DEMO_INFLUENCERS: Influencer[] = [
  {
    id: "inf-1",
    name: "Priya Malik",
    phone: "+919876543210",
    email: "priya@creator.in",
    is_verified: true,
    is_active: true,
    total_orders_driven: 24,
    total_revenue_driven: 42500,
    total_commission_earned: 4250,
    assigned_coupons: ["PRIYA20"],
    created_at: new Date().toISOString(),
  },
  {
    id: "inf-2",
    name: "Rohan Verma",
    phone: "+919888877777",
    email: "rohan@fragrance.in",
    is_verified: false,
    is_active: true,
    total_orders_driven: 12,
    total_revenue_driven: 21600,
    total_commission_earned: 1800,
    assigned_coupons: ["ROHAN15"],
    created_at: new Date().toISOString(),
  },
];

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [activeTab, setActiveTab] = useState<"coupons" | "influencers">("coupons");

  const [coupons, setCoupons] = useState<Coupon[]>([]);
  const [influencers, setInfluencers] = useState<Influencer[]>([]);
  const [loading, setLoading] = useState(false);
  const [statusMsg, setStatusMsg] = useState<{ text: string; isError?: boolean } | null>(null);

  const [searchTerm, setSearchTerm] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [showArchivedCoupons, setShowArchivedCoupons] = useState(false);

  const [showCouponModal, setShowCouponModal] = useState(false);
  const [editingCoupon, setEditingCoupon] = useState<Coupon | null>(null);

  const [showInfluencerModal, setShowInfluencerModal] = useState(false);
  const [editingInfluencer, setEditingInfluencer] = useState<Influencer | null>(null);

  const token = typeof window !== "undefined" ? localStorage.getItem("promo_token") : null;

  useEffect(() => {
    const storedUser = localStorage.getItem("promo_user");
    if (!token || !storedUser) {
      router.push("/login");
      return;
    }
    try {
      setUser(JSON.parse(storedUser));
      loadAllData(token);
    } catch {
      router.push("/login");
    }
  }, [token, router]);

  const fetchCoupons = async (t: string, includeArchived = showArchivedCoupons) => {
    try {
      setCoupons(await fetchOpsCoupons(t, includeArchived));
      return;
    } catch {}
    setCoupons((prev) => (prev.length > 0 ? prev : DEMO_COUPONS));
  };

  const fetchInfluencers = async (t: string) => {
    try {
      setInfluencers(await fetchOpsInfluencers(t));
      return;
    } catch {}
    setInfluencers((prev) => (prev.length > 0 ? prev : DEMO_INFLUENCERS));
  };

  const loadAllData = async (curToken?: string) => {
    const t = curToken || token;
    if (!t) return;
    setLoading(true);
    await Promise.all([fetchCoupons(t), fetchInfluencers(t)]);
    setLoading(false);
  };

  const handleLogout = () => {
    localStorage.removeItem("promo_token");
    localStorage.removeItem("promo_user");
    router.push("/login");
  };

  const handleToggleCoupon = async (id: string) => {
    if (token) {
      try {
        await toggleOpsCoupon(token, id);
        setStatusMsg({ text: "Coupon status updated." });
        fetchCoupons(token);
        return;
      } catch (err) {
        if (err instanceof OpsApiError) {
          setStatusMsg({ text: err.message, isError: true });
          return;
        }
      }
    }
    setCoupons((prev) => prev.map((c) => (c.id === id ? { ...c, is_active: !c.is_active } : c)));
    setStatusMsg({ text: "Coupon status toggled." });
  };

  const handleCouponSubmit = async (
    payload: Record<string, unknown>,
    existingCoupon?: Coupon | null
  ) => {
    const codeStr = String(payload.code || "");

    if (token) {
      try {
        if (existingCoupon) {
          await updateOpsCoupon(token, existingCoupon.id, payload);
          setStatusMsg({ text: `Coupon '${codeStr}' updated successfully.` });
          setEditingCoupon(null);
        } else {
          await createOpsCoupon(token, payload);
          setStatusMsg({ text: `Coupon ${codeStr} created.` });
          setShowCouponModal(false);
        }
        fetchCoupons(token);
        return;
      } catch (err) {
        if (err instanceof OpsApiError) {
          setStatusMsg({ text: err.message, isError: true });
          return;
        }
      }
    }

    if (existingCoupon) {
      setCoupons((prev) =>
        prev.map((c) =>
          c.id === existingCoupon.id
            ? {
                ...c,
                code: codeStr,
                description: (payload.description as string | null) || undefined,
                discount_type: payload.discount_type as "percentage" | "flat",
                discount_value: Number(payload.discount_value),
                max_discount_cap:
                  payload.max_discount_cap != null ? Number(payload.max_discount_cap) : undefined,
                min_order_value: Number(payload.min_order_value || 0),
                min_quantity: Number(payload.min_quantity || 0),
                total_usage_limit:
                  payload.total_usage_limit != null ? Number(payload.total_usage_limit) : undefined,
                per_user_limit: Number(payload.per_user_limit || 1),
                is_active: Boolean(payload.is_active),
                influencer_id: (payload.influencer_id as string | null) || undefined,
                influencer_name:
                  influencers.find((inf) => inf.id === payload.influencer_id)?.name ||
                  c.influencer_name,
              }
            : c
        )
      );
      setStatusMsg({ text: `Coupon '${codeStr}' updated.` });
      setEditingCoupon(null);
    } else {
      const localCoupon: Coupon = {
        id: "c-" + Date.now(),
        code: codeStr,
        description: (payload.description as string | null) || undefined,
        coupon_type: payload.coupon_type as "generic" | "influencer",
        discount_type: payload.discount_type as "percentage" | "flat",
        discount_value: Number(payload.discount_value),
        max_discount_cap:
          payload.max_discount_cap != null ? Number(payload.max_discount_cap) : undefined,
        min_order_value: Number(payload.min_order_value || 0),
        min_quantity: Number(payload.min_quantity || 0),
        commission_type: (payload.commission_type as "flat" | "percentage" | null) || undefined,
        commission_value:
          payload.commission_value != null ? Number(payload.commission_value) : undefined,
        per_user_limit: Number(payload.per_user_limit || 1),
        usage_count: 0,
        total_usage_limit:
          payload.total_usage_limit != null ? Number(payload.total_usage_limit) : undefined,
        is_active: true,
        created_at: new Date().toISOString(),
      };
      setCoupons((prev) => [localCoupon, ...prev]);
      setStatusMsg({ text: `Coupon ${codeStr} created.` });
      setShowCouponModal(false);
    }
  };

  const handleDeleteCoupon = async (c: Coupon) => {
    const confirmed = window.confirm(
      `Archive (soft delete) coupon '${c.code}'? You can restore it later.`
    );
    if (!confirmed) return;

    if (token) {
      try {
        await archiveOpsCoupon(token, c.id);
        setStatusMsg({ text: `Coupon '${c.code}' archived.` });
        fetchCoupons(token);
        return;
      } catch (err) {
        if (err instanceof OpsApiError) {
          setStatusMsg({ text: err.message, isError: true });
          return;
        }
      }
    }

    setCoupons((prev) =>
      prev.map((item) => (item.id === c.id ? { ...item, is_deleted: true, is_active: false } : item))
    );
    setStatusMsg({ text: `Coupon '${c.code}' archived.` });
  };

  const handleRestoreCoupon = async (c: Coupon) => {
    if (token) {
      try {
        await restoreOpsCoupon(token, c.id);
        setStatusMsg({ text: `Coupon '${c.code}' restored.` });
        fetchCoupons(token);
        return;
      } catch (err) {
        if (err instanceof OpsApiError) {
          setStatusMsg({ text: err.message, isError: true });
          return;
        }
      }
    }

    setCoupons((prev) =>
      prev.map((item) => (item.id === c.id ? { ...item, is_deleted: false, is_active: true } : item))
    );
    setStatusMsg({ text: `Coupon '${c.code}' restored.` });
  };

  const handleInfluencerSubmit = async (
    payload: Record<string, unknown>,
    existingInfluencer?: Influencer | null
  ) => {
    const name = String(payload.name || "");

    if (token) {
      try {
        if (existingInfluencer) {
          await updateOpsInfluencer(token, existingInfluencer.id, payload);
          setStatusMsg({ text: `Influencer '${name}' updated successfully.` });
          setEditingInfluencer(null);
        } else {
          await createOpsInfluencer(token, payload);
          setStatusMsg({ text: `Influencer ${name} registered.` });
          setShowInfluencerModal(false);
        }
        fetchInfluencers(token);
        return;
      } catch (err) {
        if (err instanceof OpsApiError) {
          setStatusMsg({ text: err.message, isError: true });
          return;
        }
      }
    }

    if (existingInfluencer) {
      setInfluencers((prev) =>
        prev.map((i) =>
          i.id === existingInfluencer.id
            ? {
                ...i,
                name,
                phone: String(payload.phone || ""),
                email: (payload.email as string | null) || undefined,
                is_active: Boolean(payload.is_active),
              }
            : i
        )
      );
      setStatusMsg({ text: `Influencer '${name}' updated.` });
      setEditingInfluencer(null);
    } else {
      const localInf: Influencer = {
        id: "inf-" + Date.now(),
        name,
        phone: String(payload.phone || ""),
        email: (payload.email as string | null) || undefined,
        is_verified: false,
        is_active: true,
        total_orders_driven: 0,
        total_revenue_driven: 0,
        total_commission_earned: 0,
        assigned_coupons: [],
        created_at: new Date().toISOString(),
      };
      setInfluencers((prev) => [localInf, ...prev]);
      setStatusMsg({ text: `Influencer ${name} registered.` });
      setShowInfluencerModal(false);
    }
  };

  const handleToggleInfluencer = async (id: string) => {
    if (token) {
      try {
        await toggleOpsInfluencer(token, id);
        setStatusMsg({ text: "Influencer status updated." });
        fetchInfluencers(token);
        return;
      } catch (err) {
        if (err instanceof OpsApiError) {
          setStatusMsg({ text: err.message, isError: true });
          return;
        }
      }
    }

    setInfluencers((prev) => prev.map((i) => (i.id === id ? { ...i, is_active: !i.is_active } : i)));
    setStatusMsg({ text: "Influencer status toggled." });
  };

  const handleDeleteInfluencer = async (inf: Influencer) => {
    const confirmed = window.confirm(
      `Are you sure you want to soft delete influencer '${inf.name}'?`
    );
    if (!confirmed) return;

    if (token) {
      try {
        await deleteOpsInfluencer(token, inf.id);
        setStatusMsg({ text: `Influencer '${inf.name}' has been soft deleted.` });
        fetchInfluencers(token);
        fetchCoupons(token);
        return;
      } catch (err) {
        if (err instanceof OpsApiError) {
          setStatusMsg({ text: err.message, isError: true });
          return;
        }
      }
    }

    setInfluencers((prev) => prev.filter((i) => i.id !== inf.id));
    setStatusMsg({ text: `Influencer '${inf.name}' deleted.` });
  };

  return (
    <div className="min-h-screen bg-white text-slate-900 font-sans text-xs">
      <PortalHeader user={user} onLogout={handleLogout} />

      <main className="max-w-6xl mx-auto p-6 space-y-6">
        <KpiStrip coupons={coupons} influencers={influencers} />

        {statusMsg && (
          <div
            className={`p-3 border text-xs flex justify-between items-center ${
              statusMsg.isError
                ? "bg-red-50 border-red-200 text-red-700"
                : "bg-slate-50 border-slate-200 text-slate-800"
            }`}
          >
            <span>{statusMsg.text}</span>
            <button
              onClick={() => setStatusMsg(null)}
              className="text-slate-400 hover:text-slate-700 cursor-pointer text-[11px]"
            >
              Dismiss
            </button>
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-3">
          <div className="flex items-center gap-1">
            <button
              onClick={() => setActiveTab("coupons")}
              className={`px-3 py-1.5 font-medium cursor-pointer ${
                activeTab === "coupons"
                  ? "border-b-2 border-slate-950 text-slate-950 font-semibold"
                  : "text-slate-500 hover:text-slate-800"
              }`}
            >
              Coupons ({coupons.length})
            </button>
            <button
              onClick={() => setActiveTab("influencers")}
              className={`px-3 py-1.5 font-medium cursor-pointer ${
                activeTab === "influencers"
                  ? "border-b-2 border-slate-950 text-slate-950 font-semibold"
                  : "text-slate-500 hover:text-slate-800"
              }`}
            >
              Influencers ({influencers.length})
            </button>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => loadAllData()}
              disabled={loading}
              className="px-3 py-1.5 border border-slate-300 hover:bg-slate-50 text-slate-700 rounded cursor-pointer"
            >
              {loading ? "Loading..." : "Refresh"}
            </button>

            {activeTab === "coupons" && (
              <button
                onClick={() => setShowCouponModal(true)}
                className="px-3 py-1.5 bg-slate-950 hover:bg-slate-800 text-white rounded cursor-pointer font-medium"
              >
                + New Coupon
              </button>
            )}

            {activeTab === "influencers" && (
              <button
                onClick={() => setShowInfluencerModal(true)}
                className="px-3 py-1.5 bg-slate-950 hover:bg-slate-800 text-white rounded cursor-pointer font-medium"
              >
                + Register Influencer
              </button>
            )}
          </div>
        </div>

        {activeTab === "coupons" && (
          <CouponsTab
            coupons={coupons}
            searchTerm={searchTerm}
            typeFilter={typeFilter}
            showArchivedCoupons={showArchivedCoupons}
            onSearchChange={setSearchTerm}
            onTypeFilterChange={setTypeFilter}
            onToggleArchived={(checked) => {
              setShowArchivedCoupons(checked);
              if (token) fetchCoupons(token, checked);
            }}
            onEdit={setEditingCoupon}
            onToggleStatus={handleToggleCoupon}
            onArchive={handleDeleteCoupon}
            onRestore={handleRestoreCoupon}
          />
        )}

        {activeTab === "influencers" && (
          <AffiliatesTab
            influencers={influencers}
            onEdit={setEditingInfluencer}
            onToggleStatus={handleToggleInfluencer}
            onDelete={handleDeleteInfluencer}
          />
        )}
      </main>

      <CouponFormModal
        isOpen={showCouponModal}
        editingCoupon={editingCoupon}
        influencers={influencers}
        onClose={() => {
          setShowCouponModal(false);
          setEditingCoupon(null);
        }}
        onSubmit={handleCouponSubmit}
        onValidationError={(msg) => setStatusMsg({ text: msg, isError: true })}
      />

      <AffiliateFormModal
        isOpen={showInfluencerModal}
        editingInfluencer={editingInfluencer}
        onClose={() => {
          setShowInfluencerModal(false);
          setEditingInfluencer(null);
        }}
        onSubmit={handleInfluencerSubmit}
      />
    </div>
  );
}
