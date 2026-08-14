"use client";

import { motion } from "framer-motion";
import Link from "next/link";
import VoicePlayer from "@/components/voice-review/VoicePlayer";

interface Review {
  id: string;
  orderId: string;
  customer: string;
  date: string;
  rating: number;
  confidence: number;
  transcript: string;
  audioUrl: string;
  sentiment: "positive" | "neutral" | "negative";
}

const sampleReviews: Review[] = [
  {
    id: "rev-1",
    orderId: "#1023",
    customer: "Sarah K.",
    date: "Jan 15, 2024",
    rating: 5,
    confidence: 0.94,
    transcript:
      "I love this pizza! The crust was perfectly crispy and the cheese was melted just right. Will definitely order again!",
    audioUrl: "/placeholder-voice.mp3",
    sentiment: "positive",
  },
  {
    id: "rev-2",
    orderId: "#1022",
    customer: "Mohamed A.",
    date: "Jan 14, 2024",
    rating: 4,
    confidence: 0.87,
    transcript:
      "The garlic knots were amazing, but the pizza was a bit cold when it arrived. Still very tasty though.",
    audioUrl: "/placeholder-voice.mp3",
    sentiment: "positive",
  },
  {
    id: "rev-3",
    orderId: "#1021",
    customer: "Lina R.",
    date: "Jan 13, 2024",
    rating: 3,
    confidence: 0.76,
    transcript:
      "The pizza was okay, but delivery took longer than expected. The toppings could have been more generous.",
    audioUrl: "/placeholder-voice.mp3",
    sentiment: "neutral",
  },
];

const sentimentStyles = {
  positive: "bg-green-500/20 text-green-400",
  neutral: "bg-orange-500/20 text-orange-400",
  negative: "bg-red-500/20 text-red-400",
};

export default function ReviewsPage() {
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
            <span className="text-orange-500">Voice</span> Review Center
          </h1>
          <p className="text-gray-400 mt-2">
            AI-transcribed reviews from your recent orders
          </p>
        </motion.div>

        {/* Stats overview */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
          {[
            { label: "Total Reviews", value: "12", color: "text-orange-400" },
            { label: "Avg Rating", value: "4.2", color: "text-yellow-400" },
            { label: "AI Confidence", value: "88%", color: "text-green-400" },
          ].map((stat, i) => (
            <motion.div
              key={stat.label}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.1 }}
              className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6 text-center"
            >
              <div className={`text-3xl font-bold ${stat.color}`}>
                {stat.value}
              </div>
              <div className="text-sm text-gray-400 mt-1">{stat.label}</div>
            </motion.div>
          ))}
        </div>

        {/* Reviews list */}
        <div className="space-y-4">
          {sampleReviews.map((review, index) => (
            <motion.div
              key={review.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.1 }}
              className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6"
            >
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center text-sm font-bold">
                    {review.customer.charAt(0)}
                  </div>
                  <div>
                    <div className="font-semibold">{review.customer}</div>
                    <div className="text-xs text-gray-400">
                      Order {review.orderId} · {review.date}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={`px-3 py-1 rounded-full text-xs font-medium ${
                      sentimentStyles[review.sentiment]
                    }`}
                  >
                    {review.sentiment}
                  </span>
                </div>
              </div>

              <VoicePlayer
                audioUrl={review.audioUrl}
                transcript={review.transcript}
                confidence={review.confidence}
                rating={review.rating}
              />
            </motion.div>
          ))}
        </div>
      </div>
    </main>
  );
}