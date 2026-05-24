<p align="center">
  <h1 align="center">🌸 Closira AI Support</h1>
  <p align="center">
    <strong>Intelligent, SOP-Grounded AI Customer Support for SMBs</strong>
  </p>
  <p align="center">
    Built for Bloom Aesthetics Clinic · Powered by Google Gemini 1.5 Flash (Free Tier)
  </p>
  <p align="center">
    <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
    <img src="https://img.shields.io/badge/Gemini-1.5--Flash-4285F4?style=for-the-badge&logo=google-gemini&logoColor=white" alt="Gemini">
    <img src="https://img.shields.io/badge/Pydantic-v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white" alt="Pydantic">
    <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="License">
  </p>
</p>

---

## 📖 Overview

**Closira AI Support** is a production-ready, multi-agent AI customer support workflow engine designed for small and medium businesses. Built as a showcase project for **Bloom Aesthetics Clinic**, it demonstrates how LLM-powered agents can handle real customer inquiries safely, accurately, and professionally — without hallucinating, inventing services, or providing medical advice.

The system routes every customer message through a **4-layer escalation pipeline**, answers questions strictly from a **JSON-based Standard Operating Procedure (SOP)**, qualifies leads through natural conversation, and generates structured summaries for the clinic team.

### ✨ Why This Project Matters

| Problem | Closira's Solution |
|---|---|
| LLMs hallucinate facts | 🔒 SOP-only grounding with 8-point hallucination prevention |
| Chatbots miss urgent issues | 🚨 4-layer escalation detection (keyword → heuristic → sentiment → LLM) |
| Generic responses lose leads | 📋 Structured lead qualification with progressive data collection |
| No visibility for staff | 📊 Auto-generated conversation summaries with SOP gap analysis |
| Unsafe for healthcare-adjacent use | 🛡️ Hard-coded safety rules — never gives medical advice |

---

## 🚀 Key Features

- **🔒 SOP-Grounded FAQ** — Answers strictly from a JSON knowledge base; admits when it doesn't know
- **📋 Lead Qualification** — Collects treatment interest, returning client status, and preferred date naturally
- **🚨 4-Layer Escalation Detection** — Keyword scan → heuristic check → sentiment analysis → LLM classification
- **📊 Conversation Summaries** — Auto-generated structured reports with SOP gaps and next actions
- **🎯 Confidence Scoring** — Dual-source blend: keyword match (40%) + LLM self-assessment (60%)
- **🛡️ Hallucination Prevention** — 8-point defence-in-depth strategy across prompt and application layers
- **🌸 Bloom Persona** — Warm, professional, concise AI receptionist personality
- **📝 Audit Trail** — Every escalation logged to persistent JSON with full context
- **🔄 Retry Logic** — Exponential backoff on all API calls via `tenacity`
- **🎨 Coloured CLI** — Beautiful terminal interface with contextual formatting via `colorama`

---

## 🏗️ Architecture

```mermaid
flowchart TB
    USER["👤 Customer"] -->|Message| CLI["🖥️ CLI Interface<br/>(main.py)"]
    CLI --> WF["⚙️ Workflow Engine<br/>(workflow.py)"]

    WF --> MEM["💾 Conversation Memory<br/>20-message sliding window"]

    WF --> FAQ_CHECK["📖 FAQ Agent"]
    FAQ_CHECK --> CONF["🎯 Confidence Scorer<br/>keyword 40% + LLM 60%"]

    WF --> ESC_PIPE["🚨 Escalation Pipeline"]

    subgraph Escalation["4-Layer Escalation Detection"]
        direction TB
        L1["🔑 Layer 1: Keywords<br/>40+ trigger patterns"]
        L2["📊 Layer 2: Heuristics<br/>unanswered ≥ 2, confidence < 0.6"]
        L3["😤 Layer 3: Sentiment<br/>angry/negative detection"]
        L4["🤖 Layer 4: LLM<br/>nuanced analysis"]
        L1 --> L2 --> L3 --> L4
    end

    ESC_PIPE --> Escalation

    WF --> QUAL["📋 Qualification Agent<br/>Treatment, returning, date"]
    WF --> SUM["📊 Summary Agent<br/>Structured report"]

    FAQ_CHECK -.->|SOP Lookup| SOP["📄 sop.json<br/>Knowledge Base"]
    QUAL -.->|SOP Context| SOP

    Escalation -->|"Escalate!"| HANDOFF["🙋 Human Handoff"]
    SUM --> REPORT["📋 Conversation Report<br/>Intent · Lead Data · SOP Gaps"]

    style HANDOFF fill:#ffcdd2,stroke:#c62828
    style USER fill:#e3f2fd,stroke:#1565c0
    style Escalation fill:#fff3e0,stroke:#e65100
```

---

## 🛠️ Tech Stack

| Technology | Version | Purpose |
|---|---|---|
| 🐍 **Python** | 3.11+ | Core runtime |
| 🤖 **Gemini API** | Gemini 1.5 Flash | LLM backbone for all agents (Free Tier) |
| 📐 **Pydantic** | v2.5+ | Strict data validation & serialisation |
| 🎨 **Colorama** | 0.4.6+ | Cross-platform coloured terminal output |
| 🔄 **Tenacity** | 8.2+ | Retry logic with exponential backoff |
| 🔐 **python-dotenv** | 1.0+ | Environment variable management |

---

## 📁 Project Structure

```
closira-ai-support/
│
├── 📄 README.md                      # This file
├── 📄 prompt_design.md               # AI engineering design document
├── 📄 requirements.txt               # Python dependencies
├── 📄 .env.example                   # Environment variable template
├── 📄 .gitignore                     # Git ignore rules
│
├── 📂 app/                           # Application source code
│   ├── 📄 __init__.py                # Package initialisation
│   ├── 📄 main.py                    # CLI entry point & terminal UI
│   ├── 📄 workflow.py                # Workflow orchestration engine
│   ├── 📄 prompts.py                 # System prompt library (all agents)
│   ├── 📄 models.py                  # Pydantic v2 domain models
│   ├── 📄 config.py                  # Centralised configuration
│   ├── 📄 logger.py                  # Structured logging + escalation log
│   │
│   ├── 📂 agents/                    # Agent implementations
│   │   ├── 📄 __init__.py
│   │   ├── 📄 faq_agent.py           # SOP-grounded FAQ answering
│   │   ├── 📄 escalation_agent.py    # 4-layer escalation detection
│   │   ├── 📄 qualification_agent.py # Lead qualification
│   │   └── 📄 summary_agent.py       # Conversation summarisation
│   │
│   └── 📂 utils/                     # Shared utilities
│       ├── 📄 __init__.py
│       ├── 📄 confidence.py          # Dual-source confidence scoring
│       ├── 📄 conversation_memory.py # In-memory conversation state
│       ├── 📄 sentiment.py           # Keyword + LLM sentiment analysis
│       └── 📄 sop_loader.py          # SOP JSON loader & search
│
├── 📂 data/                          # Knowledge base
│   └── 📄 sop.json                   # Standard Operating Procedure
│
└── 📂 logs/                          # Runtime logs
    ├── 📄 app.log                    # Application log
    └── 📄 escalation_logs.json       # Escalation audit trail
```

---

## ⚡ Installation

### Prerequisites

- Python 3.11 or higher
- A Google Gemini API key ([get one here](https://aistudio.google.com/))

### Step-by-Step Setup

```bash
# 1️⃣ Clone the repository
git clone https://github.com/your-username/closira-ai-support.git
cd closira-ai-support

# 2️⃣ Create a virtual environment
python -m venv venv

# 3️⃣ Activate the virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 4️⃣ Install dependencies
pip install -r requirements.txt

# 5️⃣ Configure environment variables
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux

# 6️⃣ Add your Gemini API key to .env
# Open .env and replace your_key_here with your actual key
```

---

## ⚙️ Configuration

All configuration is managed through environment variables in the `.env` file:

| Variable | Description | Default | Required |
|---|---|---|---|
| `GEMINI_API_KEY` | Your Google Gemini API key | — | ✅ Yes |
| `GEMINI_MODEL` | LLM model to use | `gemini-1.5-flash` | ❌ No |
| `GEMINI_TEMPERATURE` | Response randomness (0.0–1.0) | `0.2` | ❌ No |
| `GEMINI_MAX_TOKENS` | Max tokens per response | `1024` | ❌ No |
| `CONFIDENCE_THRESHOLD` | Escalation confidence threshold | `0.6` | ❌ No |
| `LOG_LEVEL` | Logging verbosity | `INFO` | ❌ No |
| `SOP_PATH` | Path to SOP knowledge base | `data/sop.json` | ❌ No |
| `ESCALATION_LOG_PATH` | Path to escalation log file | `logs/escalation_logs.json` | ❌ No |

---

## ▶️ How to Run

```bash
python -m app.main
```

You'll see the Bloom Aesthetics welcome screen:

```
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║        🌸  CLOSIRA AI SUPPORT  —  Bloom Aesthetics Clinic    ║
║                                                              ║
║        Intelligent Customer Support Workflow Engine           ║
║        Powered by GPT-4 · SOP-Grounded · Safe & Reliable     ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
```

### CLI Commands

| Command | Action |
|---|---|
| `exit` / `quit` / `bye` | End conversation & generate summary |
| `summary` / `/summary` | Generate summary without ending |
| `help` | Show available commands |

---

## 💬 Sample Workflow

Here's a realistic conversation exchange showcasing the full workflow:

```
🤖 Bloom:
   👋 Hello! Welcome to Bloom Aesthetics Clinic.
   I'm Bloom, your virtual assistant. How can I help you today?

👤 You: Hi! What treatments do you offer?

🤖 Bloom:
   We offer a range of premium aesthetic treatments including:
   • Botox (from £200) — Anti-wrinkle injections, 30 minutes
   • Dermal Fillers (from £250) — Volume restoration, 45 minutes
   • Chemical Peels (from £120) — Skin texture improvement, 30 minutes
   • Microneedling (from £180) — Collagen stimulation, 60 minutes
   • Free Consultations — 20-minute personalised treatment planning

   Would you like more details about any of these, or would you like
   to book a free consultation?

👤 You: How much is Botox?

🤖 Bloom:
   Botox treatments start from £200. The session takes approximately
   30 minutes and is performed by our qualified practitioners.

   Would you like to book a free consultation to discuss your options?

   That's great! To help me assist you better, could you tell me
   what type of treatment you're interested in?

👤 You: I'm interested in Botox please

🤖 Bloom:
   Excellent choice! Botox is one of our most popular treatments.
   Have you visited Bloom Aesthetics before?

👤 You: No, this would be my first time

🤖 Bloom:
   Welcome! As a first-time visitor, please arrive 10 minutes early
   to complete a brief medical questionnaire.
   What day or time would work best for you?

👤 You: Next Tuesday afternoon would be great

🤖 Bloom:
   Perfect! Let me put together a summary for the team.

   ============================================================
   📋 CONVERSATION SUMMARY
   ============================================================

   **Customer Intent:** Book a Botox consultation

   **Important Details Collected:**
   - Interested in Botox treatment
   - First-time visitor
   - Preferred date: next Tuesday afternoon

   **Lead Qualification:**
   | Field              | Value                     |
   |--------------------|---------------------------|
   | Treatment Interest | Botox                     |
   | Returning Client   | No (first visit)          |
   | Preferred Date     | Next Tuesday afternoon    |

   **Escalation:** None

   **SOP Gaps Detected:** None

   **Recommended Next Action:** Schedule Botox consultation for
   next Tuesday afternoon. Send first-visit instructions via email.
```

---

## 🚨 Escalation Logic

### The 4-Layer Pipeline

Every customer message passes through a progressive escalation detection pipeline. Each layer acts as a filter — if any layer triggers, the message is escalated immediately:

| Layer | Method | Speed | Cost | What It Catches |
|---|---|---|---|---|
| **1. 🔑 Keyword Scan** | Substring match against 40+ trigger words | <1ms | Free | "discount", "complaint", "pregnant", "lawyer", "refund" |
| **2. 📊 Heuristics** | Conversation state analysis | <1ms | Free | 2+ unanswered questions, confidence below 0.6 |
| **3. 😤 Sentiment** | Keyword-based sentiment classification | <1ms | Free | Angry or negative emotional signals |
| **4. 🤖 LLM Analysis** | Gemini 1.5 Flash classification | ~500ms | Free | Subtle complaints, implicit requests, nuanced context |

### Escalation Categories

| Category | Example Trigger | Auto-Response |
|---|---|---|
| 🗣️ Complaint | "I'm very disappointed with my last visit" | Empathetic acknowledgment + human handoff |
| 🏥 Medical Question | "Is Botox safe during pregnancy?" | Immediate escalation — never answers medical Qs |
| 💰 Pricing Negotiation | "Can you give me a discount?" | Redirects to team member |
| 🙋 Human Request | "I want to speak to a real person" | Immediate handoff |
| ⚠️ Safety Concern | "I had an adverse reaction" | Priority escalation |
| ⚖️ Legal Inquiry | "I'm contacting my solicitor" | Immediate escalation |
| 😤 Angry Sentiment | Profanity, aggressive language | De-escalation + handoff |
| ❓ Low Confidence | FAQ confidence below 0.6 threshold | Honest "I'll check" + handoff |

---

## 🛡️ Safety Guardrails

The system enforces **absolute prohibitions** — these are non-negotiable rules woven into every agent prompt:

| Rule | Category | Why |
|---|---|---|
| 🚫 **NEVER** provide medical advice | Health | Legal liability, patient safety |
| 🚫 **NEVER** negotiate or speculate about pricing | Business | Revenue protection, consistency |
| 🚫 **NEVER** invent or fabricate services | Accuracy | Trust and customer expectations |
| 🚫 **NEVER** guess practitioner availability | Operations | Scheduling integrity |
| 🚫 **NEVER** fabricate practitioner qualifications | Professional | Regulatory compliance |
| ✅ **ALWAYS** escalate when uncertain | Safety Net | Catches all edge cases |
| ✅ **ALWAYS** admit when information isn't available | Honesty | Builds trust over time |

---

## 🧠 Prompt Engineering

This project features a sophisticated **layered prompt architecture** with:

- **Shared Preamble** — Grounding rules, tone rules, and escalation instructions injected into every agent
- **Per-Agent Specialisation** — Custom response formats, confidence protocols, and output schemas
- **SOP Injection** — Full knowledge base embedded in system prompts for grounded responses
- **Dual Confidence Scoring** — 40% keyword SOP match + 60% LLM self-assessment

📄 **Full details:** See [`prompt_design.md`](./prompt_design.md) for the complete AI engineering design document with architecture diagrams, code examples, and trade-off analysis.

---

## 🔮 Future Improvements

| Improvement | Priority | Description |
|---|---|---|
| 🌐 **Web UI** | High | React/Next.js frontend with real-time chat interface |
| 🗄️ **Database Persistence** | High | PostgreSQL/SQLite for conversation history & lead data |
| 🌍 **Multi-Language Support** | Medium | i18n for multilingual customer base |
| 🔍 **Vector Search (RAG)** | Medium | Embedding-based SOP retrieval for larger knowledge bases |
| 🔗 **Webhook Integrations** | Medium | Slack/Teams notifications for escalations |
| 📊 **Analytics Dashboard** | Low | Conversation metrics, SOP gap trends, escalation rates |
| 🧪 **A/B Testing Framework** | Low | Compare prompt variations for response quality |
| 📱 **WhatsApp Integration** | Medium | Direct integration via WhatsApp Business API |
| 🔐 **Authentication** | High | User sessions and role-based access control |
| 📈 **Load Testing** | Low | Performance benchmarks under concurrent sessions |

---

## 🎬 Demo Video

> 🎥 _Coming soon — a recorded walkthrough of the full workflow including FAQ, escalation, qualification, and summary generation._

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](./LICENSE) file for details.

```
MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
```

---

## 👤 Author

**Jaysh**  
AI Engineer · Building intelligent systems for real-world businesses

---

<p align="center">
  <sub>Built with ❤️ and 🌸 — Where Beauty Meets Intelligence</sub>
</p>
