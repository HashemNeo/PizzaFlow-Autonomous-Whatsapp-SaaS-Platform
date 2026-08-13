# PizzaFlow

**AI-native WhatsApp Business automation for pizza delivery** — built as a
multi-vertical SME automation engine, orchestrated entirely through a local
Ollama instance with a **Mixture of Experts (MoE)** pattern.

## Architecture

| Component | Role | Model |
|---|---|---|
| **Router (permanent)** | Intent + sentiment classification, orchestration | `qwen3:8b` |
| **Item extractor (hot-swapped)** | Structured order JSON extraction | `qwen2.5:3b` |
| **Voice parser (hot-swapped)** | Whisper transcript cleaning | `qwen2.5:1.5b` |
| **Embedding (CPU)** | All vector operations | `qwen3-embedding:0.6b` |

**No additional model downloads are required** — this repo only uses models
you already have in Ollama.

```
WhatsApp message
      │
      ▼
┌──────────────────┐   new_order    ┌──────────────────┐
│  qwen3:8b        │ ─────────────▶ │  qwen2.5:3b      │
│  (router,        │                │  (item extractor)│
│   permanent)     │ ◀───────────── │  hot-swap 60s    │
└─────┬────────────┘                └──────────────────┘
      │ voice?
      ▼
┌──────────────────┐   transcript   ┌──────────────────┐
│  qwen2.5:1.5b    │ ─────────────▶ │  cleaned text    │
│  (voice parser)  │                │  → re-route      │
│  hot-swap 60s    │                └──────────────────┘
└──────────────────┘
      │ vector search (qwen3-embedding:0.6b, CPU)
      ▼
┌─────────────┐    ┌─────────────────────────────────────────┐
│   Qdrant    │    │  store_{store_id} · 1024-dim cosine     │
│  (vectors)  │    │  indexed: context_type/category/         │
└─────────────┘    │  customer_id/branch_id                   │
                   └─────────────────────────────────────────┘
```

## Project Structure

```
backend/
├── app/
│   ├── core/
│   │   ├── config.py            # pydantic-settings + VRAM budget
│   │   ├── ollama_client.py     # generate / embed / unload / /api/ps
│   │   ├── context_manager.py   # KV-cache math + expert lifecycle
│   │   └── vector_db.py         # Qdrant collections + boosted search
│   ├── moe/
│   │   ├── ollama_controller.py # VRAM-aware MoE orchestrator
│   │   ├── context_manager.py   # router/menu context builders
│   │   ├── router.py            # intent router + expert dispatch
│   │   ├── schemas.py           # Pydantic outputs (RouterOutput, etc.)
│   │   ├── experts/
│   │   │   ├── base.py          # abstract BaseExpert
│   │   │   ├── item_extractor.py # qwen2.5:3b order extraction
│   │   │   └── voice_parser.py   # qwen2.5:1.5b transcript cleaning
│   │   └── prompts/             # router/item/voice system prompts
│   ├── vector_ingestion/
│   │   ├── embeddings.py        # batching + Redis embedding cache
│   │   └── ingest_menu.py       # menu JSON → Qdrant
│   ├── models/
│   │   └── customer.py          # SQLAlchemy Customer
│   └── db/
│       └── session.py           # async engine + session factory
├── data/
│   └── sample_pizza_menu.json   # 14 pizza items
├── tests/
│   ├── test_embed_search.py     # embed + search verification
│   └── test_moe_router.py       # MoE router + experts integration
├── requirements.txt
└── .env.example
docker-compose.yaml              # Qdrant + Redis (+ optional Postgres)
```

## Prerequisites

- **Ollama** running on `localhost:11434` with `qwen3:8b`, `qwen2.5:3b`,
  `qwen2.5:1.5b`, and `qwen3-embedding:0.6b` already pulled
- **Docker** (for Qdrant + Redis)
- **Python 3.11+**

## Setup

```bash
# 1. Start Qdrant + Redis
docker compose up -d

# (Optional) also start Postgres for production-grade persistence
docker compose --profile full up -d

# 2. Install Python dependencies
cd backend
pip install -r requirements.txt

# 3. Configure environment (copy from example)
cp .env.example .env
```

## Usage

### Ingest the sample menu

```python
import asyncio
from app.vector_ingestion.ingest_menu import ingest_menu

asyncio.run(ingest_menu(store_id="demo"))
# → {'items_ingested': 14, 'collection': 'store_demo', ...}
```

Or from the CLI:

```bash
cd backend
python -m app.vector_ingestion.ingest_menu
```

### Embed + search

```python
import asyncio
from app.core.ollama_client import OllamaClient
from app.core.vector_db import VectorDB
from app.vector_ingestion.embeddings import EmbeddingService

async def main():
    async with OllamaClient() as ollama:
        emb = EmbeddingService(ollama)
        [vector] = await emb.embed_texts([
            "I want a pizza with lots of cheese, four types, vegetarian"
        ])

        db = VectorDB()
        try:
            results = await db.search("demo", vector, top_k=5)
            for r in results:
                print(r.payload["name"], r.score)
        finally:
            await db.close()

asyncio.run(main())
```

## Verification

```bash
cd backend
python -m pytest tests/test_embed_search.py -v
python -m pytest tests/test_moe_router.py -v
```

The embed+search test suite:
1. Verifies Ollama connectivity (`/api/ps`)
2. Ingests the 14-item sample menu into `store_demo`
3. Embeds a query pizza description with `qwen3-embedding:0.6b`
4. Searches Qdrant and asserts the best match is **Quattro Formaggi**
5. Verifies payload category filtering (pizza vs drink)
6. Verifies `ContextBudgetManager` computes a sane context window

The MoE test suite:
1. Verifies the qwen3:8b router classifies intents with >90% accuracy
2. Verifies qwen2.5:3b extracts `"three large pepperonis with extra cheese"`
   → `item_id=pepperoni, quantity=3, size=large, subtotal=37.47`
3. Verifies qwen2.5:1.5b cleans a Whisper transcript (fillers removed,
   homophones fixed, numbers normalized)
4. Verifies peak VRAM stays under the 9.5GB MoE ceiling
5. Verifies angry sentiment triggers human handoff and skips extraction

## Key Design Decisions

### VRAM budget (`ollama_client.py` + `moe/ollama_controller.py`)
The core client checks the 11.5GB hard budget via `ensure_vram_available()`.
The MoE `OllamaController` additionally enforces a 9.5GB peak ceiling: before
hot-swapping in a new expert, it unloads any idle hot-swap models if the
resident router + requested expert would exceed the ceiling.

### Context budget (`context_manager.py`)
qwen3:8b GQA KV-cache costs ~0.075 MB/token. `get_max_context_tokens()`
computes the safe `num_ctx` from current VRAM usage minus 15% headroom.
When a conversation exceeds 20 turns, `expand_context_for_long_conversation`
unloads hot-swapped experts to free VRAM for a larger window.

### Hybrid search (`vector_db.py`)
Search combines cosine similarity with payload filters
(`context_type`, `category`, `customer_id`, `branch_id`) and applies an
`interaction_count` boost so popular items surface above raw-similarity ties.

### Embedding cache (`embeddings.py`)
Frequent texts (menu items, common queries) are cached in Redis
(default TTL: 24h) so repeated embedding calls skip model inference entirely.

## Roadmap

- [ ] WhatsApp webhook ingestion layer
- [ ] MoE routing prompt templates (intent → expert selection)
- [ ] Order extraction with `mathstral` (structured JSON output)
- [ ] Conversation memory via per-customer Qdrant collections
- [ ] Loyalty program scoring hooks# PizzaFlow---Autonomous-Whatsapp-SaaS-Platform
