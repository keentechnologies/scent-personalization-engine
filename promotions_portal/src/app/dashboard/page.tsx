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

  const handleLogout = () => {
    localStorage.removeItem("promo_token");
    localStorage.removeItem("promo_user");
    router.push("/login");
  };

  const handleApiError = (err: unknown, fallbackMessage: string) => {
    if (err instanceof OpsApiError && err.status === 401) {
      handleLogout();
      return;
    }
    const message = err instanceof Error && err.message ? err.message : fallbackMessage;
    setStatusMsg({ text: message, isError: true });
  };

  const fetchCoupons = async (t: string, includeArchived = showArchivedCoupons) => {
    try {
      setCoupons(await fetchOpsCoupons(t, includeArchived));
    } catch (err) {
      handleApiError(err, "Failed to load coupons from server.");
    }
  };

  const fetchInfluencers = async (t: string) => {
    try {
      setInfluencers(await fetchOpsInfluencers(t));
    } catch (err) {
      handleApiError(err, "Failed to load influencers from server.");
    }
  };

  const loadAllData = async (curToken?: string) => {
    const t = curToken || token;
    if (!t) return;
    setLoading(true);
    await Promise.all([fetchCoupons(t), fetchInfluencers(t)]);
    setLoading(false);
  };

  const handleToggleCoupon = async (id: string) => {
    if (!token) {
      handleLogout();
      return;
    }
    try {
      await toggleOpsCoupon(token, id);
      setStatusMsg({ text: "Coupon status updated." });
      fetchCoupons(token);
    } catch (err) {
      handleApiError(err, "Failed to toggle coupon.");
    }
  };

  const handleCouponSubmit = async (
    payload: Record<string, unknown>,
    existingCoupon?: Coupon | null
  ) => {
    if (!token) {
      handleLogout();
      return;
    }
    const codeStr = String(payload.code || "");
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
    } catch (err) {
      handleApiError(err, "Failed to save coupon.");
    }
  };

  const handleDeleteCoupon = async (c: Coupon) => {
    const confirmed = window.confirm(
      `Archive (soft delete) coupon '${c.code}'? You can restore it later.`
    );
    if (!confirmed) return;
    if (!token) {
      handleLogout();
      return;
    }

    try {
      await archiveOpsCoupon(token, c.id);
      setStatusMsg({ text: `Coupon '${c.code}' archived.` });
      fetchCoupons(token);
    } catch (err) {
      handleApiError(err, "Failed to archive coupon.");
    }
  };

  const handleRestoreCoupon = async (c: Coupon) => {
    if (!token) {
      handleLogout();
      return;
    }
    try {
      await restoreOpsCoupon(token, c.id);
      setStatusMsg({ text: `Coupon '${c.code}' restored.` });
      fetchCoupons(token);
    } catch (err) {
      handleApiError(err, "Failed to restore coupon.");
    }
  };

  const handleInfluencerSubmit = async (
    payload: Record<string, unknown>,
    existingInfluencer?: Influencer | null
  ) => {
    if (!token) {
      handleLogout();
      return;
    }
    const name = String(payload.name || "");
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
    } catch (err) {
      handleApiError(err, "Failed to save influencer.");
    }
  };

  const handleToggleInfluencer = async (id: string) => {
    if (!token) {
      handleLogout();
      return;
    }
    try {
      await toggleOpsInfluencer(token, id);
      setStatusMsg({ text: "Influencer status updated." });
      fetchInfluencers(token);
    } catch (err) {
      handleApiError(err, "Failed to update influencer status.");
    }
  };

  const handleDeleteInfluencer = async (inf: Influencer) => {
    const confirmed = window.confirm(
      `Are you sure you want to soft delete influencer '${inf.name}'?`
    );
    if (!confirmed) return;
    if (!token) {
      handleLogout();
      return;
    }

    try {
      await deleteOpsInfluencer(token, inf.id);
      setStatusMsg({ text: `Influencer '${inf.name}' has been soft deleted.` });
      fetchInfluencers(token);
      fetchCoupons(token);
    } catch (err) {
      handleApiError(err, "Failed to delete influencer.");
    }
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
