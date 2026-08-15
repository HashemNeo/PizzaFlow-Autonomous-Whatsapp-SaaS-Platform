"use client";

import { useRef } from "react";
import { motion } from "framer-motion";
import Map, { Marker, type MapRef } from "react-map-gl/mapbox";
import "mapbox-gl/dist/mapbox-gl.css";
import mapboxgl from "mapbox-gl";

interface Driver {
  driver_id: string;
  name: string;
  lat: number;
  lon: number;
  available: boolean;
}

interface DriverMapProps {
  drivers: Driver[];
}

export default function DriverMap({ drivers }: DriverMapProps) {
  const mapRef = useRef<MapRef | null>(null);
  const mapboxToken = process.env.NEXT_PUBLIC_MAPBOX_TOKEN;

  // Center of Cairo
  const initialViewState = {
    latitude: 30.0444,
    longitude: 31.2357,
    zoom: 11,
  };

  return (
    <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-4 h-[400px] relative overflow-hidden">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-orange-500 animate-pulse" />
          Driver Locations
        </h3>
        <span className="text-xs text-gray-400">{drivers.length} drivers tracked</span>
      </div>

      <div className="h-full w-full rounded-xl overflow-hidden relative">
        {mapboxToken ? (
          <Map
            ref={mapRef}
            initialViewState={initialViewState}
            mapboxAccessToken={mapboxToken}
            mapStyle="mapbox://styles/mapbox/dark-v11"
            mapLib={mapboxgl}
            style={{ width: "100%", height: "100%" }}
          >
            {drivers.map((driver) => (
              <Marker
                key={driver.driver_id}
                longitude={driver.lon}
                latitude={driver.lat}
                anchor="center"
              >
                <motion.div
                  className="relative group"
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                >
                  <div
                    className={`w-4 h-4 rounded-full border-2 border-white/50 shadow-lg ${
                      driver.available ? "bg-green-500" : "bg-orange-500"
                    }`}
                  />
                  {/* Tooltip */}
                  <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2 py-1 bg-black/80 backdrop-blur-md rounded text-[10px] text-white opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap pointer-events-none z-10">
                    {driver.name} ({driver.available ? "Available" : "Busy"})
                  </div>
                </motion.div>
              </Marker>
            ))}
          </Map>
        ) : (
          <div className="h-full w-full bg-[#0a0a0f] flex items-center justify-center border border-white/5 rounded-xl">
            <div className="text-center p-8">
              <div className="w-16 h-16 bg-white/5 rounded-full flex items-center justify-center mx-auto mb-4 border border-white/10">
                <span className="text-2xl">🗺️</span>
              </div>
              <p className="text-gray-400 text-sm font-medium">Map View Disabled</p>
              <p className="text-gray-500 text-xs mt-2 max-w-[200px] mx-auto">
                Add NEXT_PUBLIC_MAPBOX_TOKEN to your environment to see live driver tracking.
              </p>
              <div className="mt-4 flex flex-wrap justify-center gap-2">
                {drivers.map((d) => (
                  <div key={d.driver_id} className="w-2 h-2 rounded-full bg-orange-500/50" />
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
