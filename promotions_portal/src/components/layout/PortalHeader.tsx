"use client";

export interface UserProfile {
  id: string;
  name?: string | null;
  email?: string | null;
  phone_number?: string | null;
  roles?: string[];
}

interface PortalHeaderProps {
  user: UserProfile | null;
  onLogout: () => void;
}

export function PortalHeader({ user, onLogout }: PortalHeaderProps) {
  return (
    <header className="border-b border-slate-200 px-6 py-3 flex items-center justify-between">
      <div>
        <span className="font-semibold text-sm tracking-tight text-slate-950">
          Promotions Portal
        </span>
        <span className="text-slate-400 ml-2">/ Discounts & Affiliates</span>
      </div>

      <div className="flex items-center gap-4 text-slate-600">
        {user && (
          <span>
            {user.name || user.email || user.phone_number || "Admin"} (
            {(user.roles || []).join(", ") || "promo_admin"})
          </span>
        )}
        <button
          onClick={onLogout}
          className="text-slate-500 hover:text-slate-900 underline cursor-pointer"
        >
          Sign out
        </button>
      </div>
    </header>
  );
}
