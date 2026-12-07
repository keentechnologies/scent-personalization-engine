"use client";

import { Coupon } from "@/services/api/discounts";

interface CouponsTabProps {
  coupons: Coupon[];
  searchTerm: string;
  typeFilter: string;
  showArchivedCoupons: boolean;
  onSearchChange: (val: string) => void;
  onTypeFilterChange: (val: string) => void;
  onToggleArchived: (checked: boolean) => void;
  onEdit: (coupon: Coupon) => void;
  onToggleStatus: (id: string) => void;
  onArchive: (coupon: Coupon) => void;
  onRestore: (coupon: Coupon) => void;
}

export function CouponsTab({
  coupons,
  searchTerm,
  typeFilter,
  showArchivedCoupons,
  onSearchChange,
  onTypeFilterChange,
  onToggleArchived,
  onEdit,
  onToggleStatus,
  onArchive,
  onRestore,
}: CouponsTabProps) {
  const filteredCoupons = coupons.filter((c) => {
    const matchesSearch = c.code.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesType = typeFilter === "all" || c.coupon_type === typeFilter;
    const matchesArchived = showArchivedCoupons || !c.is_deleted;
    return matchesSearch && matchesType && matchesArchived;
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-4">
        <input
          type="text"
          placeholder="Filter by code..."
          value={searchTerm}
          onChange={(e) => onSearchChange(e.target.value)}
          className="w-64 px-3 py-1.5 border border-slate-300 rounded bg-white"
        />

        <div className="flex items-center gap-3">
          <label className="flex items-center gap-1.5 text-slate-600 cursor-pointer">
            <input
              type="checkbox"
              checked={showArchivedCoupons}
              onChange={(e) => onToggleArchived(e.target.checked)}
              className="rounded border-slate-300"
            />
            <span>Show archived</span>
          </label>

          <select
            value={typeFilter}
            onChange={(e) => onTypeFilterChange(e.target.value)}
            className="px-3 py-1.5 border border-slate-300 rounded bg-white text-slate-700"
          >
            <option value="all">All types</option>
            <option value="generic">Generic</option>
            <option value="influencer">Influencer</option>
          </select>
        </div>
      </div>

      <table className="w-full text-left border border-slate-200 divide-y divide-slate-200">
        <thead className="bg-slate-50 text-slate-600 font-medium">
          <tr>
            <th className="py-2.5 px-3">Code</th>
            <th className="py-2.5 px-3">Type</th>
            <th className="py-2.5 px-3">Discount</th>
            <th className="py-2.5 px-3">Criteria</th>
            <th className="py-2.5 px-3">Usage</th>
            <th className="py-2.5 px-3">Attribution</th>
            <th className="py-2.5 px-3">Status</th>
            <th className="py-2.5 px-3 text-right">Action</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {filteredCoupons.length === 0 ? (
            <tr>
              <td colSpan={8} className="py-8 text-center text-slate-400">
                No coupons found.
              </td>
            </tr>
          ) : (
            filteredCoupons.map((c) => (
              <tr
                key={c.id}
                className={`hover:bg-slate-50/50 ${c.is_deleted ? "bg-slate-50/70 text-slate-400" : ""}`}
              >
                <td className="py-2.5 px-3 font-mono font-semibold">{c.code}</td>
                <td className="py-2.5 px-3 text-slate-600">{c.coupon_type}</td>
                <td className="py-2.5 px-3">
                  {c.discount_type === "percentage" ? (
                    <span>
                      {c.discount_value}%
                      {c.max_discount_cap ? ` (cap ₹${c.max_discount_cap})` : ""}
                    </span>
                  ) : (
                    <span>₹{c.discount_value} flat</span>
                  )}
                </td>
                <td className="py-2.5 px-3 text-slate-500">
                  Min ₹{c.min_order_value}
                  {c.min_quantity > 0 ? ` • ${c.min_quantity} items` : ""}
                </td>
                <td className="py-2.5 px-3 font-mono">
                  <div>
                    {c.usage_count}
                    {c.total_usage_limit ? ` / ${c.total_usage_limit}` : " / ∞"}
                  </div>
                  <div className="text-[10px] font-sans text-slate-400">
                    {c.per_user_limit} / user
                  </div>
                </td>
                <td className="py-2.5 px-3 text-slate-600">
                  {c.influencer_name ? (
                    <div>
                      <div>{c.influencer_name}</div>
                      {c.commission_value != null && (
                        <div className="text-[11px] text-slate-400">
                          {c.commission_type === "percentage"
                            ? `${c.commission_value}% comm`
                            : `₹${c.commission_value}/order`}
                        </div>
                      )}
                    </div>
                  ) : (
                    "Public"
                  )}
                </td>
                <td className="py-2.5 px-3">
                  {c.is_deleted ? (
                    <span className="text-amber-700 font-medium">Archived</span>
                  ) : (
                    <span className={c.is_active ? "text-emerald-700" : "text-slate-400"}>
                      {c.is_active ? "Active" : "Paused"}
                    </span>
                  )}
                </td>
                <td className="py-2.5 px-3 text-right space-x-2 whitespace-nowrap">
                  {c.is_deleted ? (
                    <button
                      onClick={() => onRestore(c)}
                      className="text-emerald-700 hover:text-emerald-900 underline cursor-pointer font-medium"
                    >
                      Restore
                    </button>
                  ) : (
                    <>
                      <button
                        onClick={() => onEdit(c)}
                        className="text-slate-700 hover:text-slate-950 underline cursor-pointer"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() => onToggleStatus(c.id)}
                        className="text-slate-500 hover:text-slate-800 underline cursor-pointer"
                      >
                        {c.is_active ? "Pause" : "Activate"}
                      </button>
                      <button
                        onClick={() => onArchive(c)}
                        className="text-red-600 hover:text-red-800 underline cursor-pointer"
                      >
                        Archive
                      </button>
                    </>
                  )}
                </td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
