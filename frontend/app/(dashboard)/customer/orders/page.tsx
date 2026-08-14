"use client";

import { motion } from "framer-motion";
import Link from "next/link";
import PizzaCard from "@/components/pizza/PizzaCard";

const orders = [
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
  {
    id: "#1020",
    items: ["Veggie Supreme Pizza"],
    total: "$16.99",
    status: "Delivered",
    date: "Jan 10, 2024",
    itemsCount: 1,
  },
];

export default function OrdersPage() {
  return (
    <main className="min-h-screen bg-[#0a0a0f] text-white">
      <div className="max-w-7xl mx-auto px-4 py-8 pt-20">
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <Link
            href="/customer"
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
            Back to Dashboard
          </Link>
          <h1 className="font-heading text-4xl font-bold tracking-tight">
            <span className="text-orange-500">Order</span> History
          </h1>
          <p className="text-gray-400 mt-2">
            Your complete pizza journey — reorder your favorites in one tap
          </p>
        </motion.div>

        <div className="grid md:grid-cols-2 gap-6">
          {orders.map((order, i) => (
            <PizzaCard
              key={order.id}
              order={order}
              highlight={order.status === "Out for Delivery"}
            />
          ))}
        </div>
      </div>
    </main>
  );
}