"use client";

import { useEffect, useState } from "react";
import { Coupon, Influencer } from "@/services/api/discounts";

interface CouponFormModalProps {
  isOpen: boolean;
  editingCoupon: Coupon | null;
  influencers: Influencer[];
  onClose: () => void;
  onSubmit: (payload: Record<string, unknown>, existingCoupon?: Coupon | null) => Promise<void>;
  onValidationError: (message: string) => void;
}

export function CouponFormModal({
  isOpen,
  editingCoupon,
  influencers,
  onClose,
  onSubmit,
  onValidationError,
}: CouponFormModalProps) {
  const isEditing = Boolean(editingCoupon);

  const [code, setCode] = useState("");
  const [desc, setDesc] = useState("");
  const [couponType, setCouponType] = useState<"generic" | "influencer">("generic");
  const [discountType, setDiscountType] = useState<"percentage" | "flat">("percentage");
  const [discountValue, setDiscountValue] = useState<number>(10);
  const [maxCap, setMaxCap] = useState<string>("");
  const [minOrder, setMinOrder] = useState<string>("0");
  const [minQty, setMinQty] = useState<number>(0);
  const [usageLimit, setUsageLimit] = useState<string>("");
  const [perUserLimit, setPerUserLimit] = useState<number>(1);
  const [influencerId, setInfluencerId] = useState<string>("");
  const [commType, setCommType] = useState<"flat" | "percentage">("flat");
  const [commValue, setCommValue] = useState<number>(150);
  const [isActive, setIsActive] = useState<boolean>(true);

  useEffect(() => {
    if (!isOpen && !editingCoupon) return;

    if (editingCoupon) {
      setCode(editingCoupon.code);
      setDesc(editingCoupon.description || "");
      setCouponType(editingCoupon.coupon_type);
      setDiscountType(editingCoupon.discount_type === "bogo" ? "percentage" : editingCoupon.discount_type);
      setDiscountValue(editingCoupon.discount_value);
      setMaxCap(editingCoupon.max_discount_cap ? String(editingCoupon.max_discount_cap) : "");
      setMinOrder(String(editingCoupon.min_order_value || 0));
      setMinQty(editingCoupon.min_quantity || 0);
      setUsageLimit(editingCoupon.total_usage_limit ? String(editingCoupon.total_usage_limit) : "");
      setPerUserLimit(editingCoupon.per_user_limit || 1);
      setInfluencerId(editingCoupon.influencer_id || "");
      setCommType(editingCoupon.commission_type || "flat");
      setCommValue(editingCoupon.commission_value ?? 150);
      setIsActive(editingCoupon.is_active);
    } else {
      setCode("");
      setDesc("");
      setCouponType("generic");
      setDiscountType("percentage");
      setDiscountValue(10);
      setMaxCap("");
      setMinOrder("0");
      setMinQty(0);
      setUsageLimit("");
      setPerUserLimit(1);
      setInfluencerId("");
      setCommType("flat");
      setCommValue(150);
      setIsActive(true);
    }
  }, [isOpen, editingCoupon]);

  if (!isOpen && !editingCoupon) return null;

  const validateForm = (): string | null => {
    if (discountType === "percentage" && Number(discountValue) > 100) {
      return "Percentage discount cannot exceed 100%.";
    }
    if (couponType === "influencer" && commType === "percentage" && Number(commValue) > 100) {
      return "Percentage commission cannot exceed 100%.";
    }
    const perUser = Number(perUserLimit);
    if (!Number.isFinite(perUser) || perUser < 1) {
      return "Per-user usage limit must be at least 1.";
    }
    if (usageLimit.trim() !== "") {
      const total = Number(usageLimit);
      if (!Number.isFinite(total) || total < 1) {
        return "Total usage limit must be at least 1.";
      }
      if (total < perUser) {
        return "Total usage limit must be greater than or equal to the per-user limit.";
      }
    }
    return null;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!code.trim()) return;

    const error = validateForm();
    if (error) {
      onValidationError(error);
      return;
    }

    const payload: Record<string, unknown> = {
      code: code.trim().toUpperCase(),
      description: desc.trim() || null,
      discount_type: discountType,
      discount_value: Number(discountValue),
      max_discount_cap: maxCap ? Number(maxCap) : null,
      min_order_value: Number(minOrder || 0),
      min_quantity: Number(minQty || 0),
      total_usage_limit: usageLimit ? Number(usageLimit) : null,
      per_user_limit: Number(perUserLimit || 1),
      influencer_id: couponType === "influencer" && influencerId ? influencerId : null,
      commission_type: couponType === "influencer" ? commType : null,
      commission_value: couponType === "influencer" ? Number(commValue) : null,
    };

    if (isEditing) {
      payload.is_active = isActive;
    } else {
      payload.coupon_type = couponType;
    }

    await onSubmit(payload, editingCoupon);
  };

  return (
    <div className="fixed inset-0 bg-slate-900/40 flex items-center justify-center p-4 z-50">
      <div className="bg-white border border-slate-300 w-full max-w-md p-6 space-y-4">
        {isEditing && editingCoupon ? (
          <div className="flex justify-between items-center border-b border-slate-200 pb-2">
            <span className="font-semibold text-sm">Edit Coupon: {editingCoupon.code}</span>
            <span className="text-xs text-slate-400 capitalize">{editingCoupon.coupon_type}</span>
          </div>
        ) : (
          <div className="font-semibold text-sm">New Coupon</div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-600 mb-1">Code *</label>
              <input
                type="text"
                required
                placeholder="e.g. SUMMER15"
                value={code}
                onChange={(e) => setCode(e.target.value.toUpperCase())}
                className="w-full px-2.5 py-1.5 border border-slate-300 rounded font-mono uppercase bg-white"
              />
            </div>

            {isEditing ? (
              <div>
                <label className="block text-slate-600 mb-1">Status</label>
                <select
                  value={isActive ? "active" : "paused"}
                  onChange={(e) => setIsActive(e.target.value === "active")}
                  className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white"
                >
                  <option value="active">Active</option>
                  <option value="paused">Paused</option>
                </select>
              </div>
            ) : (
              <div>
                <label className="block text-slate-600 mb-1">Type</label>
                <select
                  value={couponType}
                  onChange={(e) => setCouponType(e.target.value as "generic" | "influencer")}
                  className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white"
                >
                  <option value="generic">Generic</option>
                  <option value="influencer">Influencer</option>
                </select>
              </div>
            )}
          </div>

          {couponType === "influencer" && (
            <div className="space-y-3 p-3 bg-slate-50 border border-slate-200 rounded">
              <div>
                <label className="block text-slate-600 mb-1">
                  {isEditing ? "Assigned Influencer" : "Influencer *"}
                </label>
                <select
                  required={!isEditing && couponType === "influencer"}
                  value={influencerId}
                  onChange={(e) => setInfluencerId(e.target.value)}
                  className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white"
                >
                  <option value="">
                    {isEditing ? "None / Unassigned" : "Select influencer..."}
                  </option>
                  {influencers.map((i) => (
                    <option key={i.id} value={i.id}>
                      {i.name} ({i.phone})
                    </option>
                  ))}
                </select>
                {!isEditing && influencers.length === 0 && (
                  <p className="text-[11px] text-amber-700 mt-1">
                    Register an influencer first in the Influencers tab.
                  </p>
                )}
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-600 mb-1">Commission Type</label>
                  <select
                    value={commType}
                    onChange={(e) => setCommType(e.target.value as "flat" | "percentage")}
                    className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white"
                  >
                    <option value="flat">Flat ₹/order</option>
                    <option value="percentage">% of subtotal</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-600 mb-1">Commission Rate *</label>
                  <input
                    type="number"
                    required
                    min={0}
                    max={commType === "percentage" ? 100 : undefined}
                    step="any"
                    value={commValue}
                    onChange={(e) => setCommValue(Number(e.target.value))}
                    className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white font-mono"
                  />
                </div>
              </div>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-600 mb-1">Discount Type</label>
              <select
                value={discountType}
                onChange={(e) => setDiscountType(e.target.value as "percentage" | "flat")}
                className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white"
              >
                <option value="percentage">Percentage (%)</option>
                <option value="flat">Flat (₹)</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-600 mb-1">Value *</label>
              <input
                type="number"
                required
                min={1}
                max={discountType === "percentage" ? 100 : undefined}
                step="any"
                value={discountValue}
                onChange={(e) => setDiscountValue(Number(e.target.value))}
                className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white font-mono"
              />
            </div>
          </div>

          {discountType === "percentage" && (
            <div>
              <label className="block text-slate-600 mb-1">Max Cap (₹)</label>
              <input
                type="number"
                placeholder="Optional ceiling (e.g. 500)"
                value={maxCap}
                onChange={(e) => setMaxCap(e.target.value)}
                className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white"
              />
            </div>
          )}

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-slate-600 mb-1">Min Spend (₹)</label>
              <input
                type="number"
                min={0}
                value={minOrder}
                onChange={(e) => setMinOrder(e.target.value)}
                className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white"
              />
            </div>
            <div>
              <label className="block text-slate-600 mb-1">Total Limit</label>
              <input
                type="number"
                min={perUserLimit || 1}
                placeholder="Unlimited"
                value={usageLimit}
                onChange={(e) => setUsageLimit(e.target.value)}
                className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white font-mono"
              />
            </div>
            <div>
              <label className="block text-slate-600 mb-1">Per-User Limit *</label>
              <input
                type="number"
                required
                min={1}
                value={perUserLimit}
                onChange={(e) => setPerUserLimit(Math.max(1, Number(e.target.value)))}
                className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white font-mono"
              />
            </div>
          </div>

          <div>
            <label className="block text-slate-600 mb-1">Description</label>
            <input
              type="text"
              placeholder={isEditing ? "Campaign description" : "Internal description"}
              value={desc}
              onChange={(e) => setDesc(e.target.value)}
              className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white"
            />
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-200">
            <button
              type="button"
              onClick={onClose}
              className="px-3 py-1.5 text-slate-600 hover:text-slate-950 cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-1.5 bg-slate-950 hover:bg-slate-800 text-white rounded cursor-pointer font-medium"
            >
              {isEditing ? "Update Coupon" : "Save"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
