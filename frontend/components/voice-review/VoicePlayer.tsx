"use client";

import { useState, useEffect, useRef } from "react";
import { motion } from "framer-motion";
import WaveSurfer from "wavesurfer.js";

interface VoicePlayerProps {
  audioUrl: string;
  transcript: string;
  confidence: number;
  rating: number;
}

export default function VoicePlayer({
  audioUrl = "/placeholder-voice.mp3",
  transcript = "I love this pizza! The crust was perfectly crispy and the cheese was melted just right. Will definitely order again!",
  confidence = 0.92,
  rating = 5,
}: VoicePlayerProps) {
  const waveformRef = useRef<HTMLDivElement>(null);
  const wsRef = useRef<WaveSurfer | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [showTranscript, setShowTranscript] = useState(false);
  const [progress, setProgress] = useState(0);
  const [duration, setDuration] = useState(0);

  useEffect(() => {
    if (waveformRef.current && !wsRef.current) {
      const ws = WaveSurfer.create({
        container: waveformRef.current,
        waveColor: "#f97316",
        progressColor: "#ef4444",
        cursorWidth: 0,
        height: 40,
        hideScrollbar: true,
        normalize: true,
      });
      wsRef.current = ws;

      ws.load(audioUrl);

      ws.on("ready", () => {
        setDuration(ws.getDuration());
      });

      ws.on("timeupdate", (time: number) => {
        setProgress(time);
      });

      ws.on("play", () => {
        setIsPlaying(true);
      });

      ws.on("pause", () => {
        setIsPlaying(false);
      });

      ws.on("finish", () => {
        setIsPlaying(false);
        setProgress(0);
      });

      ws.on("error", () => {
        setIsPlaying(false);
      });
    }

    return () => {
      if (wsRef.current) {
        wsRef.current.destroy();
        wsRef.current = null;
      }
    };
  }, [audioUrl]);

  const togglePlayback = () => {
    if (!wsRef.current) return;
    if (isPlaying) {
      wsRef.current.pause();
    } else {
      wsRef.current.play();
    }
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, "0")}`;
  };

  const getSentimentColor = (score: number) => {
    if (score >= 0.8) return "text-green-400";
    if (score >= 0.6) return "text-orange-400";
    return "text-red-400";
  };

  const getConfidenceLabel = (score: number) => {
    if (score >= 0.9) return "High";
    if (score >= 0.7) return "Medium";
    return "Low";
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6"
    >
      <div className="flex items-center gap-4 mb-4">
        <motion.button
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.95 }}
          onClick={togglePlayback}
          className="w-12 h-12 rounded-full bg-orange-500 hover:bg-orange-600 flex items-center justify-center shrink-0 transition-colors"
        >
          {isPlaying ? <PauseIcon /> : <PlayIcon />}
        </motion.button>

        <div className="flex-1 min-w-0">
          <div ref={waveformRef} className="w-full" />
          <div className="text-xs text-gray-400 mt-1">
            {formatTime(progress)} / {formatTime(duration || 30)}
          </div>
        </div>

        <motion.div
          className="text-xs font-medium whitespace-nowrap"
          animate={confidence >= 0.8 ? { opacity: [0.5, 1, 0.5] } : undefined}
          transition={{ duration: 2, repeat: Infinity }}
        >
          <span
            className={`px-3 py-1.5 rounded-full ${
              getSentimentColor(confidence)
            } bg-white/5 border border-white/10`}
          >
            AI: {getConfidenceLabel(confidence)} ·{" "}
            {Math.round(confidence * 100)}%
          </span>
        </motion.div>
      </div>

      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-1">
          {Array.from({ length: 5 }).map((_, i) => (
            <StarIcon key={i} filled={i < rating} />
          ))}
        </div>

        <motion.button
          whileHover={{ scale: 1.05 }}
          onClick={() => setShowTranscript(!showTranscript)}
          className="text-sm text-gray-400 hover:text-white transition-colors"
        >
          {showTranscript ? "Hide" : "Show"} Transcript
        </motion.button>
      </div>

      {showTranscript && (
        <motion.div
          initial={{ height: 0, opacity: 0 }}
          animate={{ height: "auto", opacity: 1 }}
          exit={{ height: 0, opacity: 0 }}
          className="mt-3 p-4 bg-white/5 rounded-lg overflow-hidden"
        >
          <p className="text-gray-300 text-sm leading-relaxed">{transcript}</p>
        </motion.div>
      )}
    </motion.div>
  );
}

function PlayIcon() {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path d="M8 5v14l11-7z" fill="currentColor" />
    </svg>
  );
}

function PauseIcon() {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path d="M6 5h4v14H6zM14 5h4v14h-4z" fill="currentColor" />
    </svg>
  );
}

function StarIcon({ filled }: { filled: boolean }) {
  return (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill={filled ? "currentColor" : "none"}
      stroke="currentColor"
      strokeWidth="1"
      className={filled ? "text-yellow-400" : "text-gray-600"}
      xmlns="http://www.w3.org/2000/svg"
    >
      <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7.91 15.15 4 9.27z" />
    </svg>
  );
}