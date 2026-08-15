"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";

const API_BASE = "http://localhost:8000/api/v1";

// ----------------------------------------------------------------------
// Types
// ----------------------------------------------------------------------
interface VectorStats {
  collection: string;
  doc_count: number;
  vector_size: number;
  distance: string;
  last_sync: string;
  embedding_model: string;
}

interface MenuItem {
  item_id: string;
  name: string;
  category: string;
  price: number;
  ingredients: string[];
  allergens: string[];
  spice_level: string;
  is_vegetarian: boolean;
  is_available: boolean;
  content: string;
}

interface FAQ {
  faq_id: string;
  question: string;
  answer: string;
  category: string;
  updated_at: number;
}

interface ModelInfo {
  name: string;
  size_vram_gb: number;
  expires_at?: string;
  details?: Record<string, unknown>;
}

interface ModelStatus {
  models: ModelInfo[];
  vram: {
    total_gb: number;
    used_gb: number;
    safe_threshold_gb: number;
    usage_percent: number;
  };
  context_window: {
    current_tokens: number;
    max_tokens: number;
    default_tokens: number;
    expanded_tokens: number;
    kv_cache_mb_per_token: number;
  };
}

interface RouterOutput {
  intent: string;
  confidence: number;
  required_expert: string | null;
  human_handoff: boolean;
}

type TabKey =
  | "vector"
  | "menu"
  | "faq"
  | "playground"
  | "models"
  | "voice";

const tabs: Array<{ key: TabKey; label: string; icon: string }> = [
  { key: "vector", label: "Vector DB", icon: "🗄️" },
  { key: "menu", label: "Menu Editor", icon: "🍕" },
  { key: "faq", label: "FAQ Editor", icon: "❓" },
  { key: "playground", label: "Prompt Test", icon: "🧪" },
  { key: "models", label: "Model Status", icon: "🤖" },
  { key: "voice", label: "Voice Parser", icon: "🎙️" },
];

export default function AIBrainPage() {
  const [activeTab, setActiveTab] = useState<TabKey>("vector");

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
            <span className="text-orange-500">AI</span> Brain
          </h1>
          <p className="text-gray-400 mt-2">
            Knowledge base, model status, and prompt testing
          </p>
        </motion.div>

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
            className="px-4 py-2 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-sm font-medium transition-colors"
          >
            Drivers
          </Link>
          <Link
            href="/admin/ai-brain"
            className="px-4 py-2 rounded-lg bg-orange-500 text-sm font-medium"
          >
            AI Brain
          </Link>
        </motion.div>

        {/* Tabs */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="flex flex-wrap gap-2 mb-8"
        >
          {tabs.map((tab) => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                activeTab === tab.key
                  ? "bg-orange-500"
                  : "bg-white/5 hover:bg-white/10 border border-white/10"
              }`}
            >
              <span className="mr-1">{tab.icon}</span>
              {tab.label}
            </button>
          ))}
        </motion.div>

        {/* Tab content */}
        <motion.div
          key={activeTab}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3 }}
        >
          {activeTab === "vector" && <VectorStatsTab />}
          {activeTab === "menu" && <MenuEditorTab />}
          {activeTab === "faq" && <FAQEditorTab />}
          {activeTab === "playground" && <PromptPlaygroundTab />}
          {activeTab === "models" && <ModelStatusTab />}
          {activeTab === "voice" && <VoiceParserTab />}
        </motion.div>
      </div>
    </main>
  );
}

// ----------------------------------------------------------------------
// Vector DB Stats Tab
// ----------------------------------------------------------------------
function VectorStatsTab() {
  const [stats, setStats] = useState<VectorStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_BASE}/admin/ai/vector-stats`)
      .then((res) => res.json())
      .then((data) => {
        setStats(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-gray-500 text-center py-16">Loading...</div>;
  }

  if (!stats) {
    return <div className="text-gray-500 text-center py-16">No data</div>;
  }

  return (
    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
      <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
        <div className="text-3xl font-bold text-orange-400">
          {stats.doc_count}
        </div>
        <div className="text-sm text-gray-400 mt-1">Documents Indexed</div>
      </div>
      <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
        <div className="text-3xl font-bold text-blue-400">
          {stats.vector_size}
        </div>
        <div className="text-sm text-gray-400 mt-1">Vector Dimensions</div>
      </div>
      <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
        <div className="text-3xl font-bold text-green-400">
          {stats.distance}
        </div>
        <div className="text-sm text-gray-400 mt-1">Distance Metric</div>
      </div>
      <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
        <div className="text-sm text-gray-400">Collection</div>
        <div className="text-lg font-semibold text-orange-400 mt-1">
          {stats.collection}
        </div>
      </div>
      <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
        <div className="text-sm text-gray-400">Embedding Model</div>
        <div className="text-lg font-semibold text-blue-400 mt-1">
          {stats.embedding_model}
        </div>
      </div>
      <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
        <div className="text-sm text-gray-400">Last Sync</div>
        <div className="text-lg font-semibold text-green-400 mt-1">
          {stats.last_sync}
        </div>
      </div>
    </div>
  );
}

// ----------------------------------------------------------------------
// Menu Editor Tab
// ----------------------------------------------------------------------
function MenuEditorTab() {
  const [items, setItems] = useState<MenuItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<MenuItem | null>(null);
  const [reindexing, setReindexing] = useState(false);
  const [form, setForm] = useState({
    name: "",
    category: "classic",
    price: 9.99,
    content: "",
    is_vegetarian: false,
    is_available: true,
  });

  const fetchMenu = () => {
    fetch(`${API_BASE}/admin/ai/menu`)
      .then((res) => res.json())
      .then((data) => {
        setItems(data.items || []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    fetchMenu();
  }, []);

  const handleCreate = async () => {
    try {
      const res = await fetch(`${API_BASE}/admin/ai/menu`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      if (res.ok) {
        setShowForm(false);
        setForm({
          name: "",
          category: "classic",
          price: 9.99,
          content: "",
          is_vegetarian: false,
          is_available: true,
        });
        fetchMenu();
      }
    } catch (e) {
      console.error("Failed to create menu item", e);
    }
  };

  const handleDelete = async (itemId: string) => {
    if (!confirm("Delete this menu item?")) return;
    try {
      const res = await fetch(`${API_BASE}/admin/ai/menu/${itemId}`, {
        method: "DELETE",
      });
      if (res.ok) {
        fetchMenu();
      }
    } catch (e) {
      console.error("Failed to delete menu item", e);
    }
  };

  const handleReindex = async () => {
    setReindexing(true);
    try {
      await fetch(`${API_BASE}/admin/ai/menu/reindex`, { method: "POST" });
    } catch (e) {
      console.error("Re-index failed", e);
    }
    setReindexing(false);
  };

  if (loading) {
    return <div className="text-gray-500 text-center py-16">Loading...</div>;
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-lg font-semibold">
          Menu Items ({items.length})
        </h2>
        <div className="flex gap-2">
          <button
            onClick={handleReindex}
            disabled={reindexing}
            className="px-4 py-2 rounded-lg bg-blue-500/20 hover:bg-blue-500/30 text-blue-400 text-sm font-medium transition-colors disabled:opacity-50"
          >
            {reindexing ? "Re-indexing..." : "Re-index All"}
          </button>
          <button
            onClick={() => setShowForm(!showForm)}
            className="px-4 py-2 rounded-lg bg-orange-500 hover:bg-orange-600 text-sm font-medium transition-colors"
          >
            {showForm ? "Cancel" : "+ Add Item"}
          </button>
        </div>
      </div>

      {showForm && (
        <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6 mb-6">
          <h3 className="font-semibold mb-4">New Menu Item</h3>
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <label className="text-sm text-gray-400 block mb-1">Name</label>
              <input
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-orange-500"
                placeholder="e.g. Truffle Mushroom"
              />
            </div>
            <div>
              <label className="text-sm text-gray-400 block mb-1">Category</label>
              <select
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-orange-500"
              >
                <option value="classic">Classic</option>
                <option value="specialty">Specialty</option>
                <option value="vegetarian">Vegetarian</option>
                <option value="gourmet">Gourmet</option>
              </select>
            </div>
            <div>
              <label className="text-sm text-gray-400 block mb-1">Price ($)</label>
              <input
                type="number"
                step="0.25"
                value={form.price}
                onChange={(e) =>
                  setForm({ ...form, price: parseFloat(e.target.value) || 0 })
                }
                className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-orange-500"
              />
            </div>
            <div className="flex items-end gap-4">
              <label className="flex items-center gap-2 text-sm text-gray-400">
                <input
                  type="checkbox"
                  checked={form.is_vegetarian}
                  onChange={(e) =>
                    setForm({ ...form, is_vegetarian: e.target.checked })
                  }
                  className="accent-orange-500"
                />
                Vegetarian
              </label>
              <label className="flex items-center gap-2 text-sm text-gray-400">
                <input
                  type="checkbox"
                  checked={form.is_available}
                  onChange={(e) =>
                    setForm({ ...form, is_available: e.target.checked })
                  }
                  className="accent-orange-500"
                />
                Available
              </label>
            </div>
            <div className="md:col-span-2">
              <label className="text-sm text-gray-400 block mb-1">
                Description
              </label>
              <textarea
                value={form.content}
                onChange={(e) => setForm({ ...form, content: e.target.value })}
                className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-orange-500 min-h-[80px]"
                placeholder="Describe the pizza for AI embedding..."
              />
            </div>
          </div>
          <button
            onClick={handleCreate}
            disabled={!form.name}
            className="mt-4 px-4 py-2 rounded-lg bg-orange-500 hover:bg-orange-600 text-sm font-medium transition-colors disabled:opacity-50"
          >
            Create Item
          </button>
        </div>
      )}

      <div className="space-y-3">
        {items.map((item) => (
          <div
            key={item.item_id}
            className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-xl p-4 flex items-center justify-between"
          >
            <div>
              <div className="font-medium">
                {item.name}
                <span className="ml-2 text-sm text-gray-500">
                  {item.item_id}
                </span>
              </div>
              <div className="text-sm text-gray-400 mt-1">
                {item.category} · ${item.price.toFixed(2)} ·{" "}
                {item.spice_level}
                {item.is_vegetarian && " · 🌱"}
                {!item.is_available && " · ⛔"}
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => handleDelete(item.item_id)}
                className="px-3 py-1.5 rounded-lg bg-red-500/20 hover:bg-red-500/30 text-red-400 text-xs font-medium transition-colors"
              >
                Delete
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ----------------------------------------------------------------------
// FAQ Editor Tab
// ----------------------------------------------------------------------
function FAQEditorTab() {
  const [faqs, setFaqs] = useState<FAQ[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    question: "",
    answer: "",
    category: "general",
  });

  const fetchFaqs = () => {
    fetch(`${API_BASE}/admin/ai/faq`)
      .then((res) => res.json())
      .then((data) => {
        setFaqs(data.faqs || []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    fetchFaqs();
  }, []);

  const handleCreate = async () => {
    try {
      const res = await fetch(`${API_BASE}/admin/ai/faq`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      if (res.ok) {
        setShowForm(false);
        setForm({ question: "", answer: "", category: "general" });
        fetchFaqs();
      }
    } catch (e) {
      console.error("Failed to create FAQ", e);
    }
  };

  const handleDelete = async (faqId: string) => {
    if (!confirm("Delete this FAQ?")) return;
    try {
      const res = await fetch(`${API_BASE}/admin/ai/faq/${faqId}`, {
        method: "DELETE",
      });
      if (res.ok) {
        fetchFaqs();
      }
    } catch (e) {
      console.error("Failed to delete FAQ", e);
    }
  };

  if (loading) {
    return <div className="text-gray-500 text-center py-16">Loading...</div>;
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-lg font-semibold">FAQs ({faqs.length})</h2>
        <button
          onClick={() => setShowForm(!showForm)}
          className="px-4 py-2 rounded-lg bg-orange-500 hover:bg-orange-600 text-sm font-medium transition-colors"
        >
          {showForm ? "Cancel" : "+ Add FAQ"}
        </button>
      </div>

      {showForm && (
        <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6 mb-6">
          <h3 className="font-semibold mb-4">New FAQ</h3>
          <div className="space-y-4">
            <div>
              <label className="text-sm text-gray-400 block mb-1">Question</label>
              <input
                value={form.question}
                onChange={(e) => setForm({ ...form, question: e.target.value })}
                className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-orange-500"
                placeholder="e.g. What are your delivery hours?"
              />
            </div>
            <div>
              <label className="text-sm text-gray-400 block mb-1">Answer</label>
              <textarea
                value={form.answer}
                onChange={(e) => setForm({ ...form, answer: e.target.value })}
                className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-orange-500 min-h-[80px]"
                placeholder="Answer..."
              />
            </div>
            <div>
              <label className="text-sm text-gray-400 block mb-1">Category</label>
              <select
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-orange-500"
              >
                <option value="general">General</option>
                <option value="delivery">Delivery</option>
                <option value="menu">Menu</option>
                <option value="payment">Payment</option>
                <option value="tracking">Tracking</option>
              </select>
            </div>
          </div>
          <button
            onClick={handleCreate}
            disabled={!form.question || !form.answer}
            className="mt-4 px-4 py-2 rounded-lg bg-orange-500 hover:bg-orange-600 text-sm font-medium transition-colors disabled:opacity-50"
          >
            Create FAQ
          </button>
        </div>
      )}

      <div className="space-y-3">
        {faqs.map((faq) => (
          <div
            key={faq.faq_id}
            className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-xl p-4"
          >
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="font-medium">{faq.question}</div>
                <div className="text-sm text-gray-400 mt-1">{faq.answer}</div>
                <div className="text-xs text-gray-500 mt-2">
                  {faq.category} · {faq.faq_id}
                </div>
              </div>
              <button
                onClick={() => handleDelete(faq.faq_id)}
                className="ml-4 px-3 py-1.5 rounded-lg bg-red-500/20 hover:bg-red-500/30 text-red-400 text-xs font-medium transition-colors shrink-0"
              >
                Delete
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ----------------------------------------------------------------------
// Prompt Playground Tab
// ----------------------------------------------------------------------
function PromptPlaygroundTab() {
  const [message, setMessage] = useState(
    "I want a large pepperoni pizza and garlic bread"
  );
  const [output, setOutput] = useState<RouterOutput | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleTest = async () => {
    setLoading(true);
    setError("");
    setOutput(null);
    try {
      const res = await fetch(`${API_BASE}/admin/ai/test-prompt`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message }),
      });
      const data = await res.json();
      if (res.ok) {
        setOutput(data.output);
      } else {
        setError(data.detail || "Test failed");
      }
    } catch (e) {
      setError("Failed to reach backend");
    }
    setLoading(false);
  };

  return (
    <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
      <h2 className="text-lg font-semibold mb-4">Prompt Test Playground</h2>
      <p className="text-sm text-gray-400 mb-4">
        Send a test message through the MoE router and see the classified output.
      </p>

      <div className="mb-4">
        <label className="text-sm text-gray-400 block mb-1">Test Message</label>
        <textarea
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-orange-500 min-h-[100px]"
          placeholder="Type a customer message..."
        />
      </div>

      <button
        onClick={handleTest}
        disabled={loading || !message}
        className="px-4 py-2 rounded-lg bg-orange-500 hover:bg-orange-600 text-sm font-medium transition-colors disabled:opacity-50"
      >
        {loading ? "Routing..." : "Send Through Router"}
      </button>

      {error && (
        <div className="mt-4 p-3 rounded-lg bg-red-500/10 text-red-400 text-sm">
          {error}
        </div>
      )}

      {output && (
        <div className="mt-4 bg-white/5 rounded-xl p-4">
          <div className="text-sm text-gray-400 mb-3">Router Output</div>
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-white/5 rounded-lg p-3">
              <div className="text-xs text-gray-500">Intent</div>
              <div className="text-orange-400 font-semibold">
                {output.intent}
              </div>
            </div>
            <div className="bg-white/5 rounded-lg p-3">
              <div className="text-xs text-gray-500">Confidence</div>
              <div className="text-green-400 font-semibold">
                {(output.confidence * 100).toFixed(1)}%
              </div>
            </div>
            <div className="bg-white/5 rounded-lg p-3">
              <div className="text-xs text-gray-500">Required Expert</div>
              <div className="text-blue-400 font-semibold">
                {output.required_expert || "None"}
              </div>
            </div>
            <div className="bg-white/5 rounded-lg p-3">
              <div className="text-xs text-gray-500">Human Handoff</div>
              <div
                className={`font-semibold ${
                  output.human_handoff ? "text-red-400" : "text-green-400"
                }`}
              >
                {output.human_handoff ? "Yes" : "No"}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ----------------------------------------------------------------------
// Model Status Tab
// ----------------------------------------------------------------------
function ModelStatusTab() {
  const [status, setStatus] = useState<ModelStatus | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_BASE}/admin/ai/models`)
      .then((res) => res.json())
      .then((data) => {
        setStatus(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-gray-500 text-center py-16">Loading...</div>;
  }

  if (!status) {
    return <div className="text-gray-500 text-center py-16">No data</div>;
  }

  return (
    <div className="space-y-6">
      {/* VRAM bar */}
      <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
        <h2 className="text-lg font-semibold mb-4">VRAM Usage</h2>
        <div className="flex justify-between text-sm mb-2">
          <span className="text-gray-400">GPU Memory</span>
          <span className="text-orange-400">
            {status.vram.used_gb} / {status.vram.total_gb} GB
          </span>
        </div>
        <div className="h-4 rounded-full bg-white/10 overflow-hidden">
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: `${status.vram.usage_percent}%` }}
            transition={{ duration: 1 }}
            className="h-full rounded-full"
            style={{
              background:
                status.vram.usage_percent > 80
                  ? "linear-gradient(90deg, #ef4444, #f97316)"
                  : "linear-gradient(90deg, #22c55e, #f97316)",
            }}
          />
        </div>
        <div className="flex justify-between text-xs mt-1">
          <span className="text-gray-500">
            Safe threshold: {status.vram.safe_threshold_gb} GB
          </span>
          <span className="text-gray-500">{status.vram.usage_percent}% used</span>
        </div>
      </div>

      {/* Context window */}
      <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
        <h2 className="text-lg font-semibold mb-4">Context Window</h2>
        <div className="flex justify-between text-sm mb-2">
          <span className="text-gray-400">Current Budget</span>
          <span className="text-blue-400">
            {status.context_window.current_tokens.toLocaleString()} tokens
          </span>
        </div>
        <div className="h-4 rounded-full bg-white/10 overflow-hidden">
          <motion.div
            initial={{ width: 0 }}
            animate={{
              width: `${
                (status.context_window.current_tokens /
                  status.context_window.max_tokens) *
                100
              }%`,
            }}
            transition={{ duration: 1 }}
            className="h-full rounded-full bg-gradient-to-r from-blue-500 to-purple-500"
          />
        </div>
        <div className="grid grid-cols-3 gap-3 mt-4 text-sm">
          <div className="bg-white/5 rounded-lg p-3">
            <div className="text-xs text-gray-500">Default</div>
            <div className="text-blue-400 font-semibold">
              {status.context_window.default_tokens.toLocaleString()}
            </div>
          </div>
          <div className="bg-white/5 rounded-lg p-3">
            <div className="text-xs text-gray-500">Expanded</div>
            <div className="text-blue-400 font-semibold">
              {status.context_window.expanded_tokens.toLocaleString()}
            </div>
          </div>
          <div className="bg-white/5 rounded-lg p-3">
            <div className="text-xs text-gray-500">Max</div>
            <div className="text-blue-400 font-semibold">
              {status.context_window.max_tokens.toLocaleString()}
            </div>
          </div>
        </div>
      </div>

      {/* Loaded models */}
      <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
        <h2 className="text-lg font-semibold mb-4">Loaded Models</h2>
        {status.models.length === 0 ? (
          <div className="text-gray-500 text-sm">
            No models currently loaded in Ollama
          </div>
        ) : (
          <div className="space-y-2">
            {status.models.map((model) => (
              <div
                key={model.name}
                className="flex items-center justify-between bg-white/5 rounded-lg px-4 py-3"
              >
                <div>
                  <div className="font-medium">{model.name}</div>
                  {model.expires_at && (
                    <div className="text-xs text-gray-500">
                      Expires: {model.expires_at}
                    </div>
                  )}
                </div>
                <span className="text-orange-400 font-semibold">
                  {model.size_vram_gb} GB
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

// ----------------------------------------------------------------------
// Voice Parser Tab
// ----------------------------------------------------------------------
function VoiceParserTab() {
  const [rawTranscript, setRawTranscript] = useState(
    "um i want uh three large pepperoni pizzas and ah two garlic breads please you know"
  );
  const [result, setResult] = useState<{
    raw_transcript: string;
    cleaned_text: string;
    corrections: string[];
    confidence: number;
  } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleTest = async () => {
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const formData = new FormData();
      formData.append("file", new Blob([""], { type: "audio/mpeg" }), "test.mp3");
      formData.append("raw_transcript", rawTranscript);

      const res = await fetch(`${API_BASE}/admin/ai/test-voice`, {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      if (res.ok) {
        setResult(data);
      } else {
        setError(data.detail || "Voice parser test failed");
      }
    } catch (e) {
      setError("Failed to reach backend");
    }
    setLoading(false);
  };

  return (
    <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
      <h2 className="text-lg font-semibold mb-4">Voice Parser Test</h2>
      <p className="text-sm text-gray-400 mb-4">
        Upload audio or paste a raw Whisper transcript to see the cleaned output.
      </p>

      <div className="mb-4">
        <label className="text-sm text-gray-400 block mb-1">
          Raw Transcript
        </label>
        <textarea
          value={rawTranscript}
          onChange={(e) => setRawTranscript(e.target.value)}
          className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-orange-500 min-h-[80px]"
          placeholder="Paste raw Whisper transcript..."
        />
      </div>

      <button
        onClick={handleTest}
        disabled={loading || !rawTranscript}
        className="px-4 py-2 rounded-lg bg-orange-500 hover:bg-orange-600 text-sm font-medium transition-colors disabled:opacity-50"
      >
        {loading ? "Parsing..." : "Run Voice Parser"}
      </button>

      {error && (
        <div className="mt-4 p-3 rounded-lg bg-red-500/10 text-red-400 text-sm">
          {error}
        </div>
      )}

      {result && (
        <div className="mt-4 space-y-4">
          <div className="bg-white/5 rounded-xl p-4">
            <div className="text-sm text-gray-400 mb-2">Raw Transcript</div>
            <div className="text-gray-300">{result.raw_transcript}</div>
          </div>
          <div className="bg-white/5 rounded-xl p-4 border border-green-500/20">
            <div className="text-sm text-gray-400 mb-2">Cleaned Output</div>
            <div className="text-green-400 font-medium">
              {result.cleaned_text}
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-white/5 rounded-xl p-4">
              <div className="text-sm text-gray-400 mb-2">Confidence</div>
              <div className="text-orange-400 font-semibold">
                {(result.confidence * 100).toFixed(1)}%
              </div>
            </div>
            <div className="bg-white/5 rounded-xl p-4">
              <div className="text-sm text-gray-400 mb-2">Corrections</div>
              <div className="text-blue-400 text-sm">
                {result.corrections.length > 0
                  ? result.corrections.join(", ")
                  : "None"}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}