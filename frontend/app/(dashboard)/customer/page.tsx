"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import PizzaCard from "@/components/pizza/PizzaCard";

const stats = [
  { label: "Total Orders", value: "12", color: "text-orange-400", icon: "🍕" },
  { label: "Active Order", value: "1", color: "text-red-400", icon: "🔥" },
  { label: "Loyalty Points", value: "450", color: "text-green-400", icon: "⭐" },
  { label: "Avg Rating", value: "4.2", color: "text-yellow-400", icon: "💬" },
];

const recentOrders = [
  {
    id: "#1023",
    items: ["Pepperoni Pizza", "Garlic Bread"],
    total: "$26.99",
    status: "Out for Delivery",
    date: "Jan 15, 2024",
    itemsCount: 2,
  },
  {
    id: "#1022",
    items: ["Margherita Pizza", "Caesar Salad"],
    total: "$24.99",
    status: "Delivered",
    date: "Jan 14, 2024",
    itemsCount: 2,
  },
  {
    id: "#1021",
    items: ["BBQ Chicken Pizza", "Wings"],
    total: "$29.50",
    status: "Delivered",
    date: "Jan 12, 2024",
    itemsCount: 2,
  },
];

export default function CustomerDashboard() {
  return (
    <main className="min-h-screen bg-[#0a0a0f] text-white">
      {/* Hero banner with pizza gradient */}
      <div className="relative overflow-hidden">
        <div
          className="absolute inset-0 opacity-20"
          style={{
            background:
              "radial-gradient(circle at 20% 50%, #f97316 0%, transparent 50%), radial-gradient(circle at 80% 20%, #ef4444 0%, transparent 40%), radial-gradient(circle at 60% 80%, #22c55e 0%, transparent 30%)",
          }}
        />
        <div className="relative max-w-7xl mx-auto px-4 py-16 pt-24">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <h1 className="font-heading text-5xl md:text-6xl font-bold tracking-tight mb-4">
              Welcome back,{" "}
              <span className="bg-gradient-to-r from-orange-400 via-red-400 to-green-400 bg-clip-text text-transparent">
                Pizza Lover
              </span>
            </h1>
            <p className="text-lg text-gray-400 max-w-xl">
              Your next slice is just a voice message away. Track, review, and
              reorder in seconds.
            </p>
          </motion.div>

          {/* Quick action buttons */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="flex flex-wrap gap-4 mt-8"
          >
            <Link
              href="/customer/tracking/1023"
              className="px-6 py-3 rounded-xl bg-orange-500 hover:bg-orange-600 font-medium transition-colors inline-flex items-center gap-2"
            >
              <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
              >
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              </svg>
              Track Live Order
            </Link>
            <Link
              href="/customer/orders"
              className="px-6 py-3 rounded-xl bg-white/10 hover:bg-white/20 border border-white/10 font-medium transition-colors inline-flex items-center gap-2"
            >
              <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
              >
                <path d="M20 12V8a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v4M4 12v6a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-6" />
                <path d="M2 12h20l-2-4H4l-2 4z" />
              </svg>
              Order History
            </Link>
            <Link
              href="/customer/reviews"
              className="px-6 py-3 rounded-xl bg-white/10 hover:bg-white/20 border border-white/10 font-medium transition-colors inline-flex items-center gap-2"
            >
              <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
              >
                <path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z" />
              </svg>
              Voice Reviews
            </Link>
          </motion.div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 pb-16">
        {/* Stats grid */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.3 }}
          className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-12"
        >
          {stats.map((stat, i) => (
            <motion.div
              key={stat.label}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 + i * 0.1 }}
              whileHover={{ scale: 1.05 }}
              className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6"
            >
              <div className="text-2xl mb-2">{stat.icon}</div>
              <div className={`text-3xl font-bold ${stat.color}`}>
                {stat.value}
              </div>
              <div className="text-sm text-gray-400 mt-1">{stat.label}</div>
            </motion.div>
          ))}
        </motion.div>

        {/* Recent orders section */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
          className="mb-8 flex items-center justify-between"
        >
          <h2 className="font-heading text-2xl font-bold">
            <span className="text-orange-500">Recent</span> Orders
          </h2>
          <Link
            href="/customer/orders"
            className="text-sm text-orange-400 hover:text-orange-300 transition-colors"
          >
            View all →
          </Link>
        </motion.div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {recentOrders.map((order, i) => (
            <PizzaCard
              key={order.id}
              order={order}
              highlight={order.status === "Out for Delivery"}
            />
          ))}
        </div>

        {/* Live tracking banner */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          className="mt-12 p-6 rounded-2xl border border-orange-500/20 bg-gradient-to-r from-orange-500/10 via-red-500/5 to-transparent"
        >
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <motion.div
                animate={{ scale: [1, 1.2, 1] }}
                transition={{ duration: 1.5, repeat: Infinity }}
                className="w-12 h-12 rounded-full bg-orange-500/20 flex items-center justify-center"
              >
                <span className="text-xl">🛵</span>
              </motion.div>
              <div>
                <div className="font-semibold">Your pizza is on the way!</div>
                <div className="text-sm text-gray-400">
                  Order #1023 · Estimated arrival in 25-35 min
                </div>
              </div>
            </div>
            <Link
              href="/customer/tracking/1023"
              className="px-4 py-2 rounded-lg bg-orange-500 hover:bg-orange-600 text-sm font-medium transition-colors whitespace-nowrap"
            >
              Live Map →
            </Link>
          </div>
        </motion.div>
      </div>
    </main>
  );
}