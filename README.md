# Digital Twin Chatbot Backend

This repository contains the backend + infra glue for my “digital twin” chatbot:

- **FastAPI + Modal** backend (Python)
- **DeepSeek** as the LLM provider (OpenAI-compatible API)
- **Supabase Edge Function** as a lightweight proxy between frontend and Modal
- Frontend (e.g. Lovable / React) talks only to the **Edge Function**, never directly to Modal or DeepSeek.

> Note: This repo omits private files like `data/` and personal prompt/context files.

---

## Overview

**Flow:**

1. **Frontend** (React/Lovable) sends `POST` requests to a Supabase Edge Function.
2. The **Edge Function** forwards the request to a **Modal** FastAPI app:
   - Adds a shared secret header `x-frontend-secret`.
3. The **Modal app**:
   - Validates the secret.
   - Builds a system prompt from local resources (omitted here).
   - Calls **DeepSeek** via the OpenAI-compatible API.
   - Stores short conversation history in a Modal Volume (`/memory`).
4. The response goes back to the Edge Function → frontend → chat UI.

---

## Repo Structure

```text
.
├── modal_app.py              # FastAPI app running on Modal
├── context.py                # Builds the system prompt (omitted in public repo)
├── resources.py              # Loads local data (LinkedIn, summary, style, facts) from ./data (omitted)
├── supabase/
│   └── functions/
│       └── chat-proxy/
│           └── index.ts      # Supabase Edge Function proxy to Modal
└── data/                     # Local data files (linkedin.pdf, summary.txt, style.txt, facts.json) – NOT committed
