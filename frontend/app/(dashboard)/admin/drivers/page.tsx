"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import DriverMap from "@/components/admin/DriverMap";

interface Driver {
  driver_id: string;
  name: string;
  phone: string;
  lat: number;
  lon: number;
  available: boolean;
  rating: number;
  assigned_order: string | null;
  branch_id: string;
}

const API_BASE = "http://localhost:8000/api/v1";

export default function DriversPage() {
  const [drivers, setDrivers] = useState<Driver[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchDrivers = () => {
    fetch(`${API_BASE}/admin/drivers`)
      .then((res) => res.json())
      .then((data) => {
        setDrivers(data.drivers || []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    fetchDrivers();
  }, []);

  const toggleAvailability = async (driverId: string) => {
    try {
      const res = await fetch(
        `${API_BASE}/admin/drivers/${driverId}/availability`,
        { method: "PATCH" }
      );
      if (res.ok) {
        fetchDrivers();
      }
    } catch (e) {
      console.error("Failed to toggle availability", e);
    }
  };

  const assignOrder = async (driverId: string, orderId: string) => {
    try {
      const res = await fetch(`${API_BASE}/admin/drivers/${driverId}/assign`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ order_id: orderId }),
      });
      if (res.ok) {
        fetchDrivers();
      } else {
        const data = await res.json();
        alert(data.detail || "Failed to assign order");
      }
    } catch (e) {
      console.error("Failed to assign order", e);
    }
  };

  const renderStars = (rating: number) => {
    return (
      <div className="flex items-center gap-0.5">
        {[1, 2, 3, 4, 5].map((star) => (
          <svg
            key={star}
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill={star <= Math.round(rating) ? "#f97316" : "none"}
            stroke="#f97316"
            strokeWidth="2"
          >
            <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z" />
          </svg>
        ))}
        <span className="ml-1 text-sm text-gray-400">{rating.toFixed(1)}</span>
      </div>
    );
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
            <span className="text-orange-500">Driver</span> Management
          </h1>
          <p className="text-gray-400 mt-2">
            Location, availability, rating, and assignment
          </p>
        </motion.div>

        {/* Map View */}
        <div className="mb-8">
          <DriverMap drivers={drivers} />
        </div>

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
            className="px-4 py-2 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-sm font-medium transition-colors"
          >
            Kitchen
          </Link>
          <Link
            href="/admin/drivers"
            className="px-4 py-2 rounded-lg bg-orange-500 text-sm font-medium"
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

        {/* Stats */}
        <div className="grid grid-cols-3 gap-4 mb-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-4 text-center"
          >
            <div className="text-3xl font-bold text-orange-400">
              {drivers.length}
            </div>
            <div className="text-sm text-gray-400 mt-1">Total Drivers</div>
          </motion.div>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
            className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-4 text-center"
          >
            <div className="text-3xl font-bold text-green-400">
              {drivers.filter((d) => d.available).length}
            </div>
            <div className="text-sm text-gray-400 mt-1">Available</div>
          </motion.div>
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4 }}
            className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-4 text-center"
          >
            <div className="text-3xl font-bold text-red-400">
              {drivers.filter((d) => !d.available).length}
            </div>
            <div className="text-sm text-gray-400 mt-1">On Delivery</div>
          </motion.div>
        </div>

        {loading ? (
          <div className="text-gray-500 text-center py-16">
            Loading drivers...
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {drivers.map((driver, i) => (
              <motion.div
                key={driver.driver_id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.1 }}
                whileHover={{ scale: 1.02 }}
                className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6"
              >
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-3">
                    <div
                      className={`w-12 h-12 rounded-full flex items-center justify-center text-lg font-bold ${
                        driver.available
                          ? "bg-gradient-to-br from-orange-500 to-red-500"
                          : "bg-white/10"
                      }`}
                    >
                      {driver.name.charAt(0)}
                    </div>
                    <div>
                      <div className="font-semibold">{driver.name}</div>
                      <div className="text-xs text-gray-400">
                        {driver.phone}
                      </div>
                    </div>
                  </div>
                  <span
                    className={`px-3 py-1 rounded-full text-xs font-medium ${
                      driver.available
                        ? "bg-green-500/20 text-green-400"
                        : "bg-red-500/20 text-red-400"
                    }`}
                  >
                    {driver.available ? "Available" : "On Delivery"}
                  </span>
                </div>

                {/* Location */}
                <div className="flex items-center gap-2 text-sm text-gray-400 mb-3">
                  <svg
                    width="14"
                    height="14"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                  >
                    <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" />
                    <circle cx="12" cy="10" r="3" />
                  </svg>
                  {driver.lat.toFixed(4)}, {driver.lon.toFixed(4)}
                  <span className="text-gray-600">·</span>
                  <span className="text-gray-500">{driver.branch_id}</span>
                </div>

                {/* Rating */}
                <div className="mb-4">{renderStars(driver.rating)}</div>

                {/* Assigned order */}
                <div className="mb-4">
                  {driver.assigned_order ? (
                    <div className="flex items-center justify-between bg-white/5 rounded-lg px-3 py-2 text-sm">
                      <span className="text-gray-400">Assigned</span>
                      <span className="text-orange-400 font-medium">
                        {driver.assigned_order}
                      </span>
                    </div>
                  ) : (
                    <div className="text-sm text-gray-500">
                      No active assignment
                    </div>
                  )}
                </div>

                {/* Toggle availability */}
                <div className="flex gap-2">
                  <button
                    onClick={() => toggleAvailability(driver.driver_id)}
                    className={`flex-1 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                      driver.available
                        ? "bg-red-500/20 hover:bg-red-500/30 text-red-400"
                        : "bg-green-500/20 hover:bg-green-500/30 text-green-400"
                    }`}
                  >
                    {driver.available ? "Mark Unavailable" : "Mark Available"}
                  </button>
                  {driver.available && (
                    <button
                      onClick={() => {
                        const orderId = prompt("Enter Order ID to assign:");
                        if (orderId) assignOrder(driver.driver_id, orderId);
                      }}
                      className="px-4 py-2 rounded-lg bg-orange-500 hover:bg-orange-600 text-sm font-medium transition-colors"
                    >
                      Assign
                    </button>
                  )}
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </main>
  );
}