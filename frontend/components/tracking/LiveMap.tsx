"use client";

import { useState, useEffect, useRef } from "react";
import { motion } from "framer-motion";
import Map, { Marker, type MapRef } from "react-map-gl/mapbox";
import "mapbox-gl/dist/mapbox-gl.css";
import mapboxgl from "mapbox-gl";

interface DriverLocation {
  latitude: number;
  longitude: number;
  bearing: number;
}

interface LiveMapProps {
  orderId: string;
  driverLocation?: DriverLocation;
  route?: Array<[number, number]>;
  destination?: { latitude: number; longitude: number };
  pickup?: { latitude: number; longitude: number };
}

const PIZZA_PLACE_POSITION = { latitude: 30.0444, longitude: 31.2357 };

export default function LiveMap({
  orderId,
  driverLocation = { latitude: 30.05, longitude: 31.22, bearing: 45 },
  route = [
    [30.0444, 31.2357],
    [30.048, 31.24],
    [30.05, 31.245],
    [30.052, 31.25],
  ],
  destination = { latitude: 30.055, longitude: 31.252 },
  pickup = PIZZA_PLACE_POSITION,
}: LiveMapProps) {
  const [driverPos, setDriverPos] = useState(driverLocation);
  const [progress, setProgress] = useState(0);
  const animationRef = useRef<number | null>(null);
  const mapRef = useRef<MapRef | null>(null);

  useEffect(() => {
    let start: number | null = null;
    const duration = 8000;

    const animate = (timestamp: number) => {
      if (!start) start = timestamp;
      const elapsed = timestamp - start;
      const t = Math.min(elapsed / duration, 1);

      const totalSegments = route.length - 1;
      const scaledT = t * totalSegments;
      const segmentIndex = Math.min(Math.floor(scaledT), totalSegments);
      const segmentProgress = scaledT - segmentIndex;

      const startLat = route[segmentIndex][0];
      const startLng = route[segmentIndex][1];
      const endLat = route[Math.min(segmentIndex + 1, totalSegments)][0];
      const endLng = route[Math.min(segmentIndex + 1, totalSegments)][1];

      const lat = startLat + (endLat - startLat) * segmentProgress;
      const lng = startLng + (endLng - startLng) * segmentProgress;

      setDriverPos({
        latitude: lat,
        longitude: lng,
        bearing: (t * 360) % 360,
      });
      setProgress(t);

      if (t < 1) {
        animationRef.current = requestAnimationFrame(animate);
      }
    };

    animationRef.current = requestAnimationFrame(animate);

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
      animationRef.current = null;
      start = null;
    };
  }, [route]);

  const mapboxToken = process.env.NEXT_PUBLIC_MAPBOX_TOKEN;

  const pulseIntensity = Math.sin(Date.now() / 500) * 0.2 + 0.8;

  const driverMarker = (
    <Marker
      longitude={driverPos.longitude}
      latitude={driverPos.latitude}
      anchor="center"
    >
      <motion.div
        className="relative w-8 h-8"
        animate={{ scale: [1, 1.15, 1] }}
        transition={{ duration: 1, repeat: Infinity }}
      >
        <div
          className="absolute inset-0 rounded-full"
          style={{
            backgroundColor: "#f97316",
            boxShadow: `0 0 ${15 * pulseIntensity}px #ef4444`,
          }}
        />
        <div className="absolute inset-[6px] rounded-full bg-white/90 flex items-center justify-center">
          <div
            className="w-3 h-3 rounded-full"
            style={{
              backgroundColor: "#f97316",
              transform: `rotate(${driverPos.bearing}deg)`,
              clipPath:
                "polygon(50% 100%, 50% 0%, 100% 40%, 50% 0%, 0% 40%)",
            }}
          />
        </div>
      </motion.div>
    </Marker>
  );

  const pickupMarker = (
    <Marker
      longitude={pickup.longitude}
      latitude={pickup.latitude}
      anchor="center"
    >
      <div className="w-4 h-4 rounded-full bg-white/50 border-2 border-white/30" />
    </Marker>
  );

  const destinationMarker = (
    <Marker
      longitude={destination.longitude}
      latitude={destination.latitude}
      anchor="center"
    >
      <motion.div
        className="w-6 h-6 rounded-full bg-green-500/30 flex items-center justify-center"
        animate={{ scale: [1, 1.2, 1] }}
        transition={{ duration: 1.5, repeat: Infinity }}
      >
        <div className="w-3 h-3 rounded-full bg-green-500" />
      </motion.div>
    </Marker>
  );

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-4 h-full"
    >
      <div className="mb-3 flex items-center justify-between">
        <span className="text-xs text-gray-400">Order #{orderId}</span>
        <span className="text-xs text-orange-400">
          {Math.round(progress * 100)}% to destination
        </span>
      </div>

      <div className="h-64 w-full rounded-xl overflow-hidden relative">
        {mapboxToken ? (
          <Map
            ref={mapRef}
            initialViewState={{
              latitude: 30.05,
              longitude: 31.24,
              zoom: 13,
            }}
            mapboxAccessToken={mapboxToken}
            mapStyle="mapbox://styles/mapbox/dark-v11"
            mapLib={mapboxgl}
            style={{ width: "100%", height: "100%" }}
          >
            {pickupMarker}
            {destinationMarker}
            {driverMarker}
          </Map>
        ) : (
          <div className="h-full w-full bg-[#0a0a0f] rounded-xl flex items-center justify-center">
            <div className="text-center">
              <motion.div
                className="w-48 h-48 border-2 border-dashed rounded-full border-orange-500/30 relative mb-4"
                initial={{ scale: 0.8, opacity: 0.5 }}
                animate={{ scale: [0.85, 1, 0.85], opacity: [0.5, 1, 0.5] }}
                transition={{
                  duration: 2,
                  repeat: Infinity,
                  ease: "easeInOut",
                }}
              >
                <motion.div
                  className="absolute w-6 h-6 bg-orange-500 rounded-full shadow-[0_0_20px_rgba(239,68,68,0.8)]"
                  style={{
                    left: `${((driverPos.longitude - 31.2) / 0.1) * 100}%`,
                    top: `${((30.06 - driverPos.latitude) / 0.1) * 100}%`,
                    transform: "translate(-50%, -50%)",
                  }}
                />
              </motion.div>
              <p className="text-gray-400 text-sm">Tracking Driver</p>
              <p className="text-orange-500 text-xs mt-1">
                Order #{orderId} - En route to you!
              </p>
              <p className="text-gray-500 text-xs mt-2">
                Add NEXT_PUBLIC_MAPBOX_TOKEN to enable live map
              </p>
            </div>
          </div>
        )}
      </div>

      <div className="mt-3 flex items-center justify-center gap-4 text-xs">
        <div className="flex items-center gap-1">
          <span className="w-3 h-3 rounded-full bg-orange-500 animate-pulse" />
          <span className="text-gray-400">Driver</span>
        </div>
        <div className="flex items-center gap-1">
          <span className="w-3 h-3 rounded-full bg-white/50" />
          <span className="text-gray-400">Pickup</span>
        </div>
        <div className="flex items-center gap-1">
          <span className="w-3 h-3 rounded-full bg-green-400" />
          <span className="text-gray-400">Destination</span>
        </div>
      </div>
    </motion.div>
  );
}