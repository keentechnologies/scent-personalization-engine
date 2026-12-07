"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { API_BASE_URL } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      await fetch(`${API_BASE_URL}/api/ops/auth/seed`, { method: "POST" }).catch(() => {});

      const res = await fetch(`${API_BASE_URL}/api/ops/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || "Wrong username or password. Please try again.");
      }

      localStorage.setItem("ops_token", data.access_token);
      localStorage.setItem("ops_user", JSON.stringify(data.user));

      router.push("/dashboard");
    } catch (err: any) {
      setError(err.message || "Cannot connect to server. Make sure internet is working.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col justify-center items-center p-4">
      <div className="w-full max-w-md bg-white border border-slate-300 rounded-lg p-6 shadow-md space-y-6">
        
        {/* Title */}
        <div className="border-b border-slate-200 pb-4 text-center">
          <h1 className="text-2xl font-bold text-slate-900">
            Factory System Login
          </h1>
          <p className="text-sm text-slate-600 mt-1">
            Enter your details below to start work
          </p>
        </div>

        {/* Error message */}
        {error && (
          <div className="p-3 bg-red-50 border border-red-300 text-red-700 text-sm font-semibold rounded">
            {error}
          </div>
        )}

        {/* Form */}
        <form onSubmit={handleLogin} className="space-y-4">
          <div>
            <label className="block text-sm font-bold text-slate-800 mb-1">
              Username
            </label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Enter username"
              required
              className="w-full px-3 py-2.5 bg-white border border-slate-400 rounded text-slate-900 text-base focus:outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100"
            />
          </div>

          <div>
            <label className="block text-sm font-bold text-slate-800 mb-1">
              Password
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              required
              className="w-full px-3 py-2.5 bg-white border border-slate-400 rounded text-slate-900 text-base focus:outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-100"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-blue-600 hover:bg-blue-700 text-white font-bold text-base rounded shadow cursor-pointer disabled:opacity-50 mt-2"
          >
            {loading ? "Logging in..." : "LOG IN"}
          </button>
        </form>

      </div>
    </div>
  );
}
