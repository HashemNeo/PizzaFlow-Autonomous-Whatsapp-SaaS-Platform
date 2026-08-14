"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { motion } from "framer-motion";
import LiveMap from "@/components/tracking/LiveMap";
import OrderStatusTimeline, {
  type OrderStatus,
} from "@/components/pizza/OrderStatusTimeline";

export default function TrackingPage() {
  const params = useParams<{ id: string }>();
  const id = params?.id || "1023";

  const orderDetails = {
    id: id,
    items: ["Pepperoni Pizza", "Garlic Bread", "Large Coke"],
    total: "$26.99",
    status: "Out for Delivery" as OrderStatus,
    driver: "Ahmed M.",
    driverPhone: "+20 100 123 4567",
    estimatedArrival: "25-35 min",
  };

  return (
    <main className="min-h-screen bg-[#0a0a0f] text-white">
      <div className="max-w-7xl mx-auto px-4 py-8 pt-20">
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-center justify-between mb-8"
        >
          <div>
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
              <span className="text-orange-500">Order</span> {orderDetails.id}
            </h1>
          </div>

          <motion.div
            animate={{ scale: [1, 1.05, 1] }}
            transition={{ duration: 2, repeat: Infinity }}
            className="px-4 py-2 rounded-full bg-green-500/20 text-green-400 text-sm font-medium inline-flex items-center gap-2"
          >
            <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
            Live
          </motion.div>
        </motion.div>

        {/* Status timeline */}
        <div className="mb-6">
          <OrderStatusTimeline currentStatus={orderDetails.status} />
        </div>

        {/* Map + details grid */}
        <div className="grid lg:grid-cols-3 gap-6 mt-6">
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            className="lg:col-span-2"
          >
            <LiveMap
              orderId={orderDetails.id}
              driverLocation={{
                latitude: 30.05,
                longitude: 31.22,
                bearing: 45,
              }}
              route={[
                [30.0444, 31.2357],
                [30.048, 31.24],
                [30.05, 31.245],
                [30.052, 31.25],
              ]}
              destination={{ latitude: 30.055, longitude: 31.252 }}
              pickup={{ latitude: 30.0444, longitude: 31.2357 }}
            />
          </motion.div>

          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            className="space-y-4"
          >
            {/* Driver card */}
            <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
              <h3 className="text-sm font-semibold text-gray-400 mb-4 uppercase tracking-wider">
                Your Driver
              </h3>
              <div className="flex items-center gap-4">
                <div className="w-14 h-14 rounded-full bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center text-xl font-bold">
                  {orderDetails.driver.charAt(0)}
                </div>
                <div>
                  <div className="font-semibold">{orderDetails.driver}</div>
                  <div className="text-sm text-gray-400 flex items-center gap-1">
                    <svg
                      width="12"
                      height="12"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                    >
                      <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z" />
                    </svg>
                    {orderDetails.driverPhone}
                  </div>
                </div>
              </div>

              <div className="mt-4 pt-4 border-t border-white/10">
                <div className="text-sm text-gray-400">Estimated arrival</div>
                <div className="text-2xl font-bold text-orange-400 mt-1">
                  {orderDetails.estimatedArrival}
                </div>
              </div>
            </div>

            {/* Order summary */}
            <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
              <h3 className="text-sm font-semibold text-gray-400 mb-4 uppercase tracking-wider">
                Order Details
              </h3>
              <div className="space-y-2">
                {orderDetails.items.map((item, i) => (
                  <div
                    key={i}
                    className="flex items-center justify-between text-sm"
                  >
                    <span className="text-gray-300">{item}</span>
                    <span className="w-1.5 h-1.5 rounded-full bg-orange-500" />
                  </div>
                ))}
              </div>
              <div className="mt-4 pt-4 border-t border-white/10 flex items-center justify-between">
                <span className="text-sm text-gray-400">Total</span>
                <span className="text-orange-400 font-semibold">
                  {orderDetails.total}
                </span>
              </div>
            </div>

            {/* Contact support */}
            <Link
              href="/customer"
              className="block w-full px-4 py-3 rounded-xl bg-white/5 hover:bg-white/10 border border-white/10 text-center text-sm text-gray-300 transition-colors"
            >
              Need help? Contact support
            </Link>
          </motion.div>
        </div>
      </div>
    </main>
  );
}