"use client";

import { useRef } from "react";
import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";
import Link from "next/link";
import { cn } from "@/lib/utils";

export interface PizzaOrder {
  id: string;
  items: string[];
  total: string;
  status: string;
  date: string;
  itemsCount: number;
}

interface PizzaCardProps {
  order: PizzaOrder;
  showReorder?: boolean;
  highlight?: boolean;
}

const statusColors: Record<string, string> = {
  Delivered: "bg-green-100/30 text-green-400 border-green-500/20",
  Processing: "bg-orange-100/30 text-orange-400 border-orange-500/20",
  "Out for Delivery": "bg-blue-100/30 text-blue-400 border-blue-500/20",
  Preparing: "bg-yellow-100/30 text-yellow-400 border-yellow-500/20",
  Baking: "bg-red-100/30 text-red-400 border-red-500/20",
};

export default function PizzaCard({
  order,
  showReorder = true,
  highlight = false,
}: PizzaCardProps) {
  const ref = useRef<HTMLDivElement>(null);

  const x = useMotionValue(0);
  const y = useMotionValue(0);

  const rotateX = useSpring(useTransform(y, [-0.5, 0.5], [12, -12]), {
    stiffness: 150,
    damping: 20,
  });
  const rotateY = useSpring(useTransform(x, [-0.5, 0.5], [-12, 12]), {
    stiffness: 150,
    damping: 20,
  });

  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!ref.current) return;
    const rect = ref.current.getBoundingClientRect();
    const width = rect.width;
    const height = rect.height;
    const mouseX = (e.clientX - rect.left) / width - 0.5;
    const mouseY = (e.clientY - rect.top) / height - 0.5;
    x.set(mouseX);
    y.set(mouseY);
  };

  const handleMouseLeave = () => {
    x.set(0);
    y.set(0);
  };

  return (
    <motion.div
      ref={ref}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      style={{ rotateX, rotateY, transformStyle: "preserve-3d" }}
      whileHover={{ scale: 1.03, z: 20 }}
      whileTap={{ scale: 0.98 }}
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ type: "spring", stiffness: 300, damping: 25 }}
      className={cn(
        "relative bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6 [transform-style:preserve-3d]",
        highlight && "border-orange-500/40 shadow-[0_0_30px_rgba(249,115,22,0.15)]"
      )}
    >
      {/* Glow accent */}
      <div
        className="absolute inset-x-0 top-0 h-1 rounded-t-2xl opacity-60"
        style={{
          background: "linear-gradient(90deg, #f97316, #ef4444, #22c55e)",
        }}
      />

      <div
        className="flex justify-between items-start mb-4"
        style={{ transform: "translateZ(30px)" }}
      >
        <div>
          <div className="text-orange-500 font-bold text-lg tracking-tight">
            {order.id}
          </div>
          <p className="text-sm text-gray-400">{order.date}</p>
        </div>
        <span
          className={cn(
            "px-3 py-1 rounded-full text-xs font-medium border",
            statusColors[order.status] ||
              "bg-gray-100/30 text-gray-400 border-white/10"
          )}
        >
          {order.status}
        </span>
      </div>

      <div
        className="text-gray-300 mb-3 leading-relaxed"
        style={{ transform: "translateZ(20px)" }}
      >
        {order.items.map((item, i) => (
          <div key={i} className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-orange-500 shrink-0" />
            {item}
          </div>
        ))}
      </div>

      <div
        className="text-sm text-gray-500 mb-4 flex items-center gap-2"
        style={{ transform: "translateZ(15px)" }}
      >
        <svg
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
        >
          <path d="M20 12V8a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v4M4 12v6a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-6" />
          <path d="M2 12h20l-2-4H4l-2 4z" />
        </svg>
        {order.itemsCount} item{order.itemsCount > 1 ? "s" : ""}
      </div>

      <div
        className="flex justify-between items-center"
        style={{ transform: "translateZ(25px)" }}
      >
        <span className="text-orange-400 font-semibold text-lg">
          {order.total}
        </span>
        {showReorder && (
          <Link
            href={`/reorder/${order.id}`}
            className="px-4 py-2 bg-orange-500 rounded-lg hover:bg-orange-600 text-sm font-medium transition-colors inline-flex items-center gap-2"
          >
            <svg
              width="14"
              height="14"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <path d="M3 12a9 9 0 1 1 9 9" />
              <path d="M3 4v5h5" />
            </svg>
            Reorder
          </Link>
        )}
      </div>
    </motion.div>
  );
}