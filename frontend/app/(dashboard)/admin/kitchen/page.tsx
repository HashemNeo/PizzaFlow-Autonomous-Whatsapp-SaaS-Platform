"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";

interface Branch {
  branch_id: string;
  name: string;
  current_load: number;
  ingredient_stock: number;
  prep_queue_depth: number;
  driver_count: number;
  specialties: string[];
}

const API_BASE = "http://localhost:8000/api/v1";

export default function KitchenPage() {
  const [branches, setBranches] = useState<Branch[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_BASE}/admin/kitchen`)
      .then((res) => res.json())
      .then((data) => {
        setBranches(data.branches || []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const loadColor = (load: number) => {
    if (load > 0.7) return "bg-red-500";
    if (load > 0.4) return "bg-orange-500";
    return "bg-green-500";
  };

  const stockColor = (stock: number) => {
    if (stock < 0.4) return "bg-red-500";
    if (stock < 0.7) return "bg-orange-500";
    return "bg-green-500";
  };

  return (
    <main className="min-h-screen bg-[#0a0a0f] text-white">
      <div className="max-w-7xl mx-auto px-4 py-8 pt-20">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <Link
            href="/admin"
            className="text-sm text-gray-400 hover:text-orange-400 transition-colors mb-2 inline-flex items-center gap-2"
          >
            <svg
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <path d="M19 12H5M12 19l-7-7 7-7" />
            </svg>
            Back to Admin
          </Link>
          <h1 className="font-heading text-4xl font-bold tracking-tight">
            <span className="text-orange-500">Kitchen</span> View
          </h1>
          <p className="text-gray-400 mt-2">
            Per-branch load, ingredient stock, and prep queue depth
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
            className="px-4 py-2 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-sm font-medium transition-colors"
          >
            Overview
          </Link>
          <Link
            href="/admin/kitchen"
            className="px-4 py-2 rounded-lg bg-orange-500 text-sm font-medium"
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

        {loading ? (
          <div className="text-gray-500 text-center py-16">
            Loading kitchen data...
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {branches.map((branch, i) => (
              <motion.div
                key={branch.branch_id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.1 }}
                whileHover={{ scale: 1.02 }}
                className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6"
              >
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <div className="font-semibold text-lg">{branch.name}</div>
                    <div className="text-sm text-gray-400">
                      {branch.branch_id} · {branch.driver_count} drivers
                    </div>
                  </div>
                  <div className="text-2xl">🍕</div>
                </div>

                {/* Current load */}
                <div className="mb-4">
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-gray-400">Current Load</span>
                    <span className="text-orange-400">
                      {Math.round(branch.current_load * 100)}%
                    </span>
                  </div>
                  <div className="h-3 rounded-full bg-white/10 overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${branch.current_load * 100}%` }}
                      transition={{ duration: 0.8 }}
                      className={`h-full rounded-full ${loadColor(branch.current_load)}`}
                    />
                  </div>
                </div>

                {/* Ingredient stock */}
                <div className="mb-4">
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-gray-400">Ingredient Stock</span>
                    <span className="text-green-400">
                      {Math.round(branch.ingredient_stock * 100)}%
                    </span>
                  </div>
                  <div className="h-3 rounded-full bg-white/10 overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${branch.ingredient_stock * 100}%` }}
                      transition={{ duration: 0.8 }}
                      className={`h-full rounded-full ${stockColor(branch.ingredient_stock)}`}
                    />
                  </div>
                </div>

                {/* Prep queue */}
                <div className="flex items-center justify-between bg-white/5 rounded-xl px-4 py-3">
                  <span className="text-sm text-gray-400">Prep Queue</span>
                  <div className="flex items-center gap-2">
                    <span className="text-2xl font-bold text-orange-400">
                      {branch.prep_queue_depth}
                    </span>
                    <span className="text-sm text-gray-500">orders</span>
                  </div>
                </div>

                {/* Specialties */}
                <div className="mt-4 flex flex-wrap gap-2">
                  {branch.specialties.map((s) => (
                    <span
                      key={s}
                      className="px-2 py-1 rounded-full bg-white/5 border border-white/10 text-xs text-gray-400"
                    >
                      {s}
                    </span>
                  ))}
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </main>
  );
}