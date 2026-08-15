"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { io, type Socket } from "socket.io-client";

interface OverviewData {
  revenue_today: number;
  active_orders: number;
  csat_score: number;
  ai_response_time_ms: number;
  vram: {
    total_gb: number;
    used_gb: number;
    safe_threshold_gb: number;
    usage_percent: number;
    loaded_models: Array<{
      name: string;
      size_vram_gb: number;
      expires_at?: string;
    }>;
  };
  context_window: {
    current_tokens: number;
    max_tokens: number;
    default_tokens: number;
    expanded_tokens: number;
    kv_cache_mb_per_token: number;
  };
  timestamp: number;
}

interface OrderEvent {
  order_id: string;
  customer: string;
  items: string[];
  total: number;
  status: string;
  branch_id: string;
  timestamp: number;
}

const API_BASE = "http://localhost:8000/api/v1";

const statusColors: Record<string, string> = {
  preparing: "bg-orange-500/20 text-orange-400",
  confirmed: "bg-blue-500/20 text-blue-400",
  out_for_delivery: "bg-green-500/20 text-green-400",
  delivered: "bg-gray-500/20 text-gray-400",
};

export default function AdminDashboard() {
  const [overview, setOverview] = useState<OverviewData | null>(null);
  const [orders, setOrders] = useState<OrderEvent[]>([]);
  const [socket, setSocket] = useState<Socket | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Fetch overview data
    fetch(`${API_BASE}/admin/overview`)
      .then((res) => res.json())
      .then((data) => {
        setOverview(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));

    // Connect to Socket.IO for real-time order feed
    const s = io("http://localhost:8000", {
      path: "/socket.io",
      transports: ["websocket", "polling"],
    });
    setSocket(s);

    s.on("connect", () => {
      s.emit("join_admin", {});
    });

    s.on("order_update", (order: OrderEvent) => {
      setOrders((prev) => [order, ...prev].slice(0, 10));
    });

    s.on("ai_update", (data: any) => {
      setOverview((prev) => {
        if (!prev) return null;
        return {
          ...prev,
          revenue_today: data.revenue_today || prev.revenue_today,
          active_orders: data.active_orders || prev.active_orders,
          csat_score: data.csat_score || prev.csat_score,
          vram: {
            ...prev.vram,
            usage_percent: data.vram_usage_percent || prev.vram.usage_percent,
            used_gb: data.vram_usage_percent 
              ? (data.vram_usage_percent / 100) * prev.vram.total_gb 
              : prev.vram.used_gb
          }
        };
      });
    });

    return () => {
      s.disconnect();
    };
  }, []);

  const stats = [
    {
      label: "Revenue Today",
      value: overview ? `$${overview.revenue_today.toFixed(2)}` : "—",
      color: "text-green-400",
      icon: "💰",
    },
    {
      label: "Active Orders",
      value: overview ? String(overview.active_orders) : "—",
      color: "text-orange-400",
      icon: "🔥",
    },
    {
      label: "CSAT Score",
      value: overview ? overview.csat_score.toFixed(1) : "—",
      color: "text-yellow-400",
      icon: "⭐",
    },
    {
      label: "AI Response Time",
      value: overview ? `${overview.ai_response_time_ms}ms` : "—",
      color: "text-blue-400",
      icon: "⚡",
    },
  ];

  return (
    <main className="min-h-screen bg-[#0a0a0f] text-white">
      <div className="max-w-7xl mx-auto px-4 py-8 pt-20">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <h1 className="font-heading text-4xl font-bold tracking-tight">
            <span className="text-orange-500">Admin</span> Control Center
          </h1>
          <p className="text-gray-400 mt-2">
            Real-time store operations, kitchen, drivers, and AI brain
          </p>
        </motion.div>

        {/* Admin nav */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="flex flex-wrap gap-3 mb-8"
        >
          <Link
            href="/admin"
            className="px-4 py-2 rounded-lg bg-orange-500 text-sm font-medium"
          >
            Overview
          </Link>
          <Link
            href="/admin/kitchen"
            className="px-4 py-2 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-sm font-medium transition-colors"
          >
            Kitchen
          </Link>
          <Link
            href="/admin/drivers"
            className="px-4 py-2 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-sm font-medium transition-colors"
          >
            Drivers
          </Link>
          <Link
            href="/admin/ai-brain"
            className="px-4 py-2 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-sm font-medium transition-colors"
          >
            AI Brain
          </Link>
        </motion.div>

        {/* KPI cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          {stats.map((stat, i) => (
            <motion.div
              key={stat.label}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 + i * 0.1 }}
              whileHover={{ scale: 1.03 }}
              className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6"
            >
              <div className="text-2xl mb-2">{stat.icon}</div>
              <div className={`text-3xl font-bold ${stat.color}`}>
                {stat.value}
              </div>
              <div className="text-sm text-gray-400 mt-1">{stat.label}</div>
            </motion.div>
          ))}
        </div>

        <div className="grid lg:grid-cols-2 gap-6">
          {/* VRAM monitor */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4 }}
            className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6"
          >
            <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <span className="text-xl">🧠</span> VRAM Monitor
            </h2>

            {overview ? (
              <>
                <div className="mb-4">
                  <div className="flex justify-between text-sm mb-2">
                    <span className="text-gray-400">GPU Memory</span>
                    <span className="text-orange-400">
                      {overview.vram.used_gb} / {overview.vram.total_gb} GB
                    </span>
                  </div>
                  <div className="h-4 rounded-full bg-white/10 overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${overview.vram.usage_percent}%` }}
                      transition={{ duration: 1 }}
                      className="h-full rounded-full"
                      style={{
                        background:
                          overview.vram.usage_percent > 80
                            ? "linear-gradient(90deg, #ef4444, #f97316)"
                            : "linear-gradient(90deg, #22c55e, #f97316)",
                      }}
                    />
                  </div>
                  <div className="flex justify-between text-xs mt-1">
                    <span className="text-gray-500">
                      Safe threshold: {overview.vram.safe_threshold_gb} GB
                    </span>
                    <span className="text-gray-500">
                      {overview.vram.usage_percent}% used
                    </span>
                  </div>
                </div>

                {/* Loaded models */}
                <div className="space-y-2">
                  <div className="text-sm text-gray-400 font-medium">
                    Loaded Models
                  </div>
                  {overview.vram.loaded_models.length > 0 ? (
                    overview.vram.loaded_models.map((model) => (
                      <div
                        key={model.name}
                        className="flex items-center justify-between text-sm bg-white/5 rounded-lg px-3 py-2"
                      >
                        <span className="text-gray-300">{model.name}</span>
                        <span className="text-orange-400">
                          {model.size_vram_gb} GB
                        </span>
                      </div>
                    ))
                  ) : (
                    <div className="text-sm text-gray-500">
                      No models currently loaded
                    </div>
                  )}
                </div>
              </>
            ) : (
              <div className="text-gray-500">Loading VRAM data...</div>
            )}
          </motion.div>

          {/* Context window */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.5 }}
            className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6"
          >
            <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <span className="text-xl">📊</span> Context Window
            </h2>

            {overview ? (
              <>
                <div className="mb-4">
                  <div className="flex justify-between text-sm mb-2">
                    <span className="text-gray-400">KV Cache Budget</span>
                    <span className="text-blue-400">
                      {overview.context_window.current_tokens.toLocaleString()} tokens
                    </span>
                  </div>
                  <div className="h-4 rounded-full bg-white/10 overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{
                        width: `${
                          (overview.context_window.current_tokens /
                            overview.context_window.max_tokens) *
                          100
                        }%`,
                      }}
                      transition={{ duration: 1 }}
                      className="h-full rounded-full bg-gradient-to-r from-blue-500 to-purple-500"
                    />
                  </div>
                  <div className="flex justify-between text-xs mt-1">
                    <span className="text-gray-500">
                      Default: {overview.context_window.default_tokens.toLocaleString()}
                    </span>
                    <span className="text-gray-500">
                      Max: {overview.context_window.max_tokens.toLocaleString()}
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3 text-sm">
                  <div className="bg-white/5 rounded-lg p-3">
                    <div className="text-gray-400">Expanded</div>
                    <div className="text-blue-400 font-semibold">
                      {overview.context_window.expanded_tokens.toLocaleString()}
                    </div>
                  </div>
                  <div className="bg-white/5 rounded-lg p-3">
                    <div className="text-gray-400">KV Cache / Token</div>
                    <div className="text-blue-400 font-semibold">
                      {overview.context_window.kv_cache_mb_per_token} MB
                    </div>
                  </div>
                </div>
              </>
            ) : (
              <div className="text-gray-500">Loading context data...</div>
            )}
          </motion.div>
        </div>

        {/* Real-time order feed */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          className="mt-8 bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6"
        >
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold flex items-center gap-2">
              <span className="text-xl">📡</span> Real-Time Order Feed
            </h2>
            <div className="flex items-center gap-2 text-sm">
              <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
              <span className="text-green-400">Live</span>
            </div>
          </div>

          {orders.length === 0 ? (
            <div className="text-gray-500 text-sm py-8 text-center">
              Waiting for incoming orders...
            </div>
          ) : (
            <div className="space-y-3">
              {orders.map((order, i) => (
                <motion.div
                  key={`${order.order_id}-${i}`}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="flex items-center justify-between bg-white/5 rounded-xl px-4 py-3"
                >
                  <div>
                    <div className="font-medium">
                      {order.customer}{" "}
                      <span className="text-gray-500 text-sm">
                        · {order.order_id}
                      </span>
                    </div>
                    <div className="text-sm text-gray-400">
                      {order.items.join(", ")}
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-orange-400 font-semibold">
                      ${order.total.toFixed(2)}
                    </span>
                    <span
                      className={`px-3 py-1 rounded-full text-xs font-medium ${
                        statusColors[order.status] || "bg-gray-500/20 text-gray-400"
                      }`}
                    >
                      {order.status.replace(/_/g, " ")}
                    </span>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </motion.div>
      </div>
    </main>
  );
}