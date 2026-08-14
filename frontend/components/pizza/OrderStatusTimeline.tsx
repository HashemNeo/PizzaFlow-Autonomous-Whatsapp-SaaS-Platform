"use client";

import type { ReactNode } from "react";
import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

export type OrderStatus =
  | "Ordered"
  | "Preparing"
  | "Baking"
  | "Out for Delivery"
  | "Delivered";

interface OrderStatusTimelineProps {
  currentStatus: OrderStatus;
}

const STEPS: { key: OrderStatus; label: string; icon: ReactNode }[] = [
  {
    key: "Ordered",
    label: "Order Received",
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M20 12V8a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v4M4 12v6a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-6" />
        <path d="M2 12h20l-2-4H4l-2 4z" />
      </svg>
    ),
  },
  {
    key: "Preparing",
    label: "Preparing",
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M14 4h6v6M20 4L10 14" />
        <circle cx="6" cy="18" r="3" />
      </svg>
    ),
  },
  {
    key: "Baking",
    label: "In the Oven",
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M12 3c2 3 2 5-2 7 3 1 3 3 0 4 3 1 3 3 0 4" />
        <path d="M12 3c-2 3-2 5 2 7-3 1-3 3 0 4-3 1-3 3 0 4" />
      </svg>
    ),
  },
  {
    key: "Out for Delivery",
    label: "On the Way",
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M5 17h-2v-6l3-5h9v11M13 6h4l3 4v7h-2" />
        <circle cx="8" cy="19" r="2" />
        <circle cx="18" cy="19" r="2" />
      </svg>
    ),
  },
  {
    key: "Delivered",
    label: "Delivered",
    icon: (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
        <path d="M22 4L12 14.01l-3-3" />
      </svg>
    ),
  },
];

const stepColors: Record<OrderStatus, string> = {
  Ordered: "#f97316",
  Preparing: "#f59e0b",
  Baking: "#ef4444",
  "Out for Delivery": "#22c55e",
  Delivered: "#22c55e",
};

export default function OrderStatusTimeline({
  currentStatus,
}: OrderStatusTimelineProps) {
  const currentIndex = STEPS.findIndex((step) => step.key === currentStatus);

  return (
    <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
      <div className="flex items-center justify-between relative">
        {/* Connecting line */}
        <div className="absolute top-6 left-0 right-0 h-0.5 bg-white/10" />
        <motion.div
          className="absolute top-6 left-0 h-0.5"
          initial={{ width: "0%" }}
          animate={{
            width: `${(currentIndex / (STEPS.length - 1)) * 100}%`,
          }}
          transition={{ duration: 1, ease: "easeInOut" }}
          style={{
            background: `linear-gradient(90deg, ${stepColors.Ordered}, ${
              stepColors[currentStatus]
            })`,
          }}
        />

        {STEPS.map((step, i) => {
          const isActive = i <= currentIndex;
          const isCurrent = i === currentIndex;
          const isPast = i < currentIndex;

          return (
            <motion.div
              key={step.key}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.1 }}
              className="relative flex flex-col items-center gap-2 flex-1"
            >
              <motion.div
                animate={
                  isCurrent
                    ? {
                        scale: [1, 1.3, 1],
                        boxShadow: [
                          `0 0 0 0 ${stepColors[currentStatus]}80`,
                          `0 0 0 12px ${stepColors[currentStatus]}00`,
                        ],
                      }
                    : { scale: 1 }
                }
                transition={
                  isCurrent
                    ? { duration: 1.5, repeat: Infinity, ease: "easeInOut" }
                    : { duration: 0.3 }
                }
                className={cn(
                  "relative z-10 w-12 h-12 rounded-full flex items-center justify-center border-2 transition-colors",
                  isActive
                    ? "text-white"
                    : "bg-white/5 text-gray-500 border-white/10",
                  isCurrent && "border-orange-500",
                  isPast && "border-green-500/40"
                )}
                style={
                  isActive
                    ? {
                        background: `linear-gradient(135deg, ${stepColors[step.key]}, ${
                          stepColors[step.key]
                        }cc)`,
                        borderColor: stepColors[step.key],
                      }
                    : undefined
                }
              >
                {step.icon}
              </motion.div>

              <span
                className={cn(
                  "text-xs font-medium text-center transition-colors",
                  isActive ? "text-white" : "text-gray-500"
                )}
              >
                {step.label}
              </span>
            </motion.div>
          );
        })}
      </div>

      {/* Current status bar */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="mt-6 p-3 rounded-lg bg-white/5 flex items-center gap-2"
      >
        <motion.div
          className="w-2.5 h-2.5 rounded-full"
          animate={{ scale: [1, 1.5, 1] }}
          transition={{ duration: 1, repeat: Infinity }}
          style={{ backgroundColor: stepColors[currentStatus] }}
        />
        <span className="text-sm text-gray-300">
          <span className="font-semibold" style={{ color: stepColors[currentStatus] }}>
            {currentStatus}
          </span>{" "}
          {currentStatus === "Out for Delivery" && "— Your pizza is almost there!"}
          {currentStatus === "Baking" && "— Smells amazing already!"}
          {currentStatus === "Preparing" && "— Fresh ingredients incoming!"}
          {currentStatus === "Delivered" && "— Enjoy your meal! 🍕"}
          {currentStatus === "Ordered" && "— Thanks for choosing PizzaFlow!"}
        </span>
      </motion.div>

      {/* ETA display */}
      <div className="mt-4 flex items-center justify-between text-xs text-gray-500">
        <span>
          Estimated arrival:{" "}
          <span className="text-gray-300">
            {currentStatus === "Delivered" ? "Arrived" : "25-35 min"}
          </span>
        </span>
        <motion.div
          className="flex items-center gap-1 text-orange-400"
          animate={{ opacity: [0.5, 1, 0.5] }}
          transition={{ duration: 2, repeat: Infinity }}
        >
          <span className="w-1.5 h-1.5 rounded-full bg-green-500" />
          Live tracking active
        </motion.div>
      </div>
    </div>
  );
}