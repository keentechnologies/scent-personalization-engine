"use client";

import { Influencer } from "@/services/api/discounts";

interface AffiliatesTabProps {
  influencers: Influencer[];
  onEdit: (influencer: Influencer) => void;
  onToggleStatus: (id: string) => void;
  onDelete: (influencer: Influencer) => void;
}

export function AffiliatesTab({
  influencers,
  onEdit,
  onToggleStatus,
  onDelete,
}: AffiliatesTabProps) {
  return (
    <div className="space-y-4">
      <table className="w-full text-left border border-slate-200 divide-y divide-slate-200">
        <thead className="bg-slate-50 text-slate-600 font-medium">
          <tr>
            <th className="py-2.5 px-3">Name</th>
            <th className="py-2.5 px-3">Phone</th>
            <th className="py-2.5 px-3">Code(s)</th>
            <th className="py-2.5 px-3 font-mono">Orders</th>
            <th className="py-2.5 px-3 font-mono">Revenue</th>
            <th className="py-2.5 px-3 font-mono">Commission Earned</th>
            <th className="py-2.5 px-3">Status</th>
            <th className="py-2.5 px-3 text-right">Action</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {influencers.length === 0 ? (
            <tr>
              <td colSpan={8} className="py-8 text-center text-slate-400">
                No influencers registered.
              </td>
            </tr>
          ) : (
            influencers.map((inf) => (
              <tr key={inf.id} className="hover:bg-slate-50/50">
                <td className="py-2.5 px-3 font-medium">
                  <div>{inf.name}</div>
                  {inf.email && (
                    <div className="text-[11px] text-slate-400 font-normal">{inf.email}</div>
                  )}
                </td>
                <td className="py-2.5 px-3 font-mono text-slate-500">
                  <div>{inf.phone}</div>
                  <div
                    className={`text-[10px] font-sans ${
                      inf.is_verified ? "text-emerald-600" : "text-amber-600"
                    }`}
                  >
                    {inf.is_verified ? "OTP Verified" : "Unverified"}
                  </div>
                </td>
                <td className="py-2.5 px-3 font-mono">
                  {inf.assigned_coupons.join(", ") || "—"}
                </td>
                <td className="py-2.5 px-3 font-mono">{inf.total_orders_driven}</td>
                <td className="py-2.5 px-3 font-mono">
                  ₹{inf.total_revenue_driven.toLocaleString()}
                </td>
                <td className="py-2.5 px-3 font-mono font-semibold">
                  {inf.total_commission_earned > 0 ? (
                    <span className="text-slate-900">
                      ₹{inf.total_commission_earned.toLocaleString()}
                    </span>
                  ) : (
                    <span className="text-slate-400">₹0</span>
                  )}
                </td>
                <td className="py-2.5 px-3">
                  <span
                    className={
                      inf.is_active
                        ? "text-emerald-700 font-medium"
                        : "text-slate-400 font-medium"
                    }
                  >
                    {inf.is_active ? "Active" : "Paused"}
                  </span>
                </td>
                <td className="py-2.5 px-3 text-right space-x-2 whitespace-nowrap">
                  <button
                    onClick={() => onEdit(inf)}
                    className="text-slate-700 hover:text-slate-950 underline cursor-pointer"
                  >
                    Edit
                  </button>
                  <button
                    onClick={() => onToggleStatus(inf.id)}
                    className="text-slate-500 hover:text-slate-800 underline cursor-pointer"
                  >
                    {inf.is_active ? "Pause" : "Activate"}
                  </button>
                  <button
                    onClick={() => onDelete(inf)}
                    className="text-red-600 hover:text-red-800 underline cursor-pointer"
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
