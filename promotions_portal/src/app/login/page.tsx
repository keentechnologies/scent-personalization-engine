"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { loginPromotionsPortal } from "@/services/api/auth";

export default function LoginPage() {
  const router = useRouter();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      const data = await loginPromotionsPortal(identifier, password);
      localStorage.setItem("promo_token", data.access_token);
      localStorage.setItem("promo_user", JSON.stringify(data.user));
      router.push("/dashboard");
      return;
    } catch (err: any) {
      setError(err.message || "Failed to sign in. Verify your credentials.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-white flex flex-col justify-center items-center p-6 text-slate-900">
      <div className="w-full max-w-sm space-y-6">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-slate-950">
            Promotions Portal
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Sign in with your email or mobile number to manage discounts and affiliates.
          </p>
        </div>

        {error && (
          <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-xs rounded">
            {error}
          </div>
        )}

        <form onSubmit={handleLogin} className="space-y-4 text-xs">
          <div>
            <label className="block font-medium text-slate-700 mb-1">
              Email or Mobile
            </label>
            <input
              type="text"
              required
              placeholder="admin@scent.in or +919876543210"
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded focus:outline-none focus:border-slate-900 bg-white"
            />
          </div>

          <div>
            <label className="block font-medium text-slate-700 mb-1">
              Password
            </label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded focus:outline-none focus:border-slate-900 bg-white"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 px-4 bg-slate-950 hover:bg-slate-800 text-white font-medium rounded transition-colors cursor-pointer disabled:opacity-50"
          >
            {loading ? "Signing in..." : "Sign In"}
          </button>
        </form>
      </div>
    </div>
  );
}
