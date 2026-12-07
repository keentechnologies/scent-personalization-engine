"use client";

import { useEffect, useState } from "react";
import { Influencer } from "@/services/api/discounts";

interface AffiliateFormModalProps {
  isOpen: boolean;
  editingInfluencer: Influencer | null;
  onClose: () => void;
  onSubmit: (
    payload: Record<string, unknown>,
    existingInfluencer?: Influencer | null
  ) => Promise<void>;
}

export function AffiliateFormModal({
  isOpen,
  editingInfluencer,
  onClose,
  onSubmit,
}: AffiliateFormModalProps) {
  const isEditing = Boolean(editingInfluencer);

  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [isActive, setIsActive] = useState(true);

  useEffect(() => {
    if (!isOpen && !editingInfluencer) return;

    if (editingInfluencer) {
      setName(editingInfluencer.name);
      setPhone(editingInfluencer.phone);
      setEmail(editingInfluencer.email || "");
      setIsActive(editingInfluencer.is_active);
    } else {
      setName("");
      setPhone("");
      setEmail("");
      setIsActive(true);
    }
  }, [isOpen, editingInfluencer]);

  if (!isOpen && !editingInfluencer) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !phone.trim()) return;

    const payload: Record<string, unknown> = {
      name: name.trim(),
      phone: phone.trim(),
      email: email.trim() || null,
    };

    if (isEditing) {
      payload.is_active = isActive;
    }

    await onSubmit(payload, editingInfluencer);
  };

  return (
    <div className="fixed inset-0 bg-slate-900/40 flex items-center justify-center p-4 z-50">
      <div className="bg-white border border-slate-300 w-full max-w-md p-6 space-y-4">
        <div className="font-semibold text-sm">
          {isEditing && editingInfluencer
            ? `Edit Influencer: ${editingInfluencer.name}`
            : "Register Influencer"}
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-600 mb-1">Name *</label>
              <input
                type="text"
                required
                placeholder="Full name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white"
              />
            </div>
            <div>
              <label className="block text-slate-600 mb-1">Phone *</label>
              <input
                type="text"
                required
                placeholder="+91..."
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white"
              />
            </div>
          </div>

          <div>
            <label className="block text-slate-600 mb-1">Email</label>
            <input
              type="email"
              placeholder="Optional email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-2.5 py-1.5 border border-slate-300 rounded bg-white"
            />
          </div>

          {isEditing && (
            <div className="flex items-center gap-2 pt-1">
              <input
                type="checkbox"
                id="editInfStatus"
                checked={isActive}
                onChange={(e) => setIsActive(e.target.checked)}
                className="rounded border-slate-300"
              />
              <label htmlFor="editInfStatus" className="text-slate-700 cursor-pointer">
                Influencer active and earning commissions
              </label>
            </div>
          )}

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
              {isEditing ? "Save Changes" : "Save"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
