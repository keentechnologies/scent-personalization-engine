"use client";

import { Coupon, Influencer } from "@/services/api/discounts";

interface KpiStripProps {
  coupons: Coupon[];
  influencers: Influencer[];
}

export function KpiStrip({ coupons, influencers }: KpiStripProps) {
  const activeCoupons = coupons.filter((c) => c.is_active && !c.is_deleted).length;
  const totalRevenue = influencers.reduce((acc, i) => acc + i.total_revenue_driven, 0);
  const totalCommission = influencers.reduce((acc, i) => acc + i.total_commission_earned, 0);

  return (
    <div className="grid grid-cols-4 border border-slate-200 divide-x divide-slate-200 bg-slate-50/50">
      <div className="p-4">
        <div className="text-slate-500">Active Coupons</div>
        <div className="text-xl font-semibold text-slate-950 mt-1">{activeCoupons}</div>
      </div>
      <div className="p-4">
        <div className="text-slate-500">Influencer Partners</div>
        <div className="text-xl font-semibold text-slate-950 mt-1">{influencers.length}</div>
      </div>
      <div className="p-4">
        <div className="text-slate-500">Revenue Driven</div>
        <div className="text-xl font-semibold text-slate-950 mt-1 font-mono">
          ₹{totalRevenue.toLocaleString()}
        </div>
      </div>
      <div className="p-4">
        <div className="text-slate-500">Commission Earned</div>
        <div className="text-xl font-semibold text-slate-950 mt-1 font-mono">
          ₹{totalCommission.toLocaleString()}
        </div>
      </div>
    </div>
  );
}
