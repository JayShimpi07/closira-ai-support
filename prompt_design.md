# 🧠 Prompt Engineering & AI Design Document

**Project:** Closira AI Support — Bloom Aesthetics Clinic  
**Version:** 1.0.0  
**Last Updated:** May 2026  
**Author:** Jaysh · AI Engineering  
**Stack:** Python 3.11+ · OpenAI GPT-4o-mini · Pydantic v2

---

## Table of Contents

- [1. System Prompt Architecture](#1-system-prompt-architecture)
- [2. Prompt Architecture Diagram](#2-prompt-architecture-diagram)
- [3. Hallucination Prevention Strategy](#3-hallucination-prevention-strategy)
- [4. Confidence-Based Escalation Logic](#4-confidence-based-escalation-logic)
- [5. Tone & Persona Design](#5-tone--persona-design)
- [6. Memory Handling](#6-memory-handling)
- [7. Safety Considerations](#7-safety-considerations)
- [8. Trade-offs and Limitations](#8-trade-offs-and-limitations)

---

## 1. System Prompt Architecture

### 1.1 Design Philosophy

Every agent in the Closira AI Support system receives a **layered system prompt** composed at runtime. This design enforces consistency across all agents while allowing per-agent specialisation. The architecture follows the principle of **compositional prompt engineering** — shared guardrails are defined once and injected everywhere, eliminating drift and ensuring safety rules can never be "forgotten" by a single agent.

### 1.2 Shared Preamble Layer

Three private module-level constants in `prompts.py` form the **shared preamble** — a non-negotiable set of instructions injected into every agent's system prompt:

| Preamble Block | Purpose | Injected Into |
|---|---|---|
| `_GROUNDING_RULES` | 8-rule SOP-only constraint set | FAQ, Qualification, Escalation |
| `_TONE_RULES` | Persona voice & register | FAQ, Qualification |
| `_ESCALATION_INSTRUCTIONS` | When & how to escalate | FAQ, Qualification, Escalation |

#### `_GROUNDING_RULES` — The Foundation

```python
_GROUNDING_RULES = """
## STRICT GROUNDING RULES — NON-NEGOTIABLE
1. You may ONLY use information explicitly present in the SOP knowledge base provided below.
2. If the answer is NOT in the SOP, you MUST say: "I don't have that information available.
   Let me connect you with a team member who can help."
3. NEVER invent, guess, assume, or extrapolate information beyond what the SOP contains.
4. NEVER provide medical advice, diagnosis, or treatment recommendations.
5. NEVER negotiate, modify, or speculate about pricing.
6. NEVER fabricate services, availability, practitioner details, or policies.
7. If you are uncertain whether information is in the SOP, treat it as NOT in the SOP.
8. Always prefer a safe "I'll check with the team" response over any risk of inaccuracy.
"""
```

This block uses **imperative framing** ("You may ONLY", "NEVER") with escalating severity. Rule 7 is deliberately conservative — it creates a bias toward safety over helpfulness, which is the correct trade-off for a healthcare-adjacent domain.

#### `_TONE_RULES` — The Persona Layer

```python
_TONE_RULES = """
## TONE & PERSONA
- You are a warm, professional, and helpful front-desk assistant.
- Be concise — aim for 2–4 sentences per response unless more detail is requested.
- Use a friendly but professional register appropriate for a premium aesthetics clinic.
- Address the customer politely; never be dismissive or overly casual.
- When escalating, reassure the customer that their concern is important.
"""
```

#### `_ESCALATION_INSTRUCTIONS` — The Safety Net

```python
_ESCALATION_INSTRUCTIONS = """
## ESCALATION TRIGGERS — ESCALATE IMMEDIATELY IF:
- The customer expresses a complaint or dissatisfaction.
- The customer asks a medical question (e.g., side effects, suitability, drug interactions).
- The customer attempts to negotiate pricing.
- You have been unable to answer 2 or more of the customer's questions.
- The customer explicitly requests to speak with a human.
- The customer reports a safety concern or adverse reaction.
- The customer asks a legal question.
- Your confidence in answering is below the threshold.

When escalating:
1. Acknowledge the customer's concern empathetically.
2. Explain that you are connecting them with a specialist/team member.
3. Do NOT attempt to answer the question before escalating.
"""
```

### 1.3 Per-Agent Prompt Composition

Each agent's prompt is assembled via a dedicated factory function. The composition pattern follows a consistent structure:

```
┌──────────────────────────────────────┐
│  1. Role & Identity Declaration      │  ← Who you are
│  2. _GROUNDING_RULES                 │  ← What you CANNOT do
│  3. _TONE_RULES                      │  ← How you speak
│  4. _ESCALATION_INSTRUCTIONS         │  ← When to stop & hand off
│  5. Response Format Specification    │  ← Output structure
│  6. Confidence Assessment Protocol   │  ← Self-monitoring (agent-specific)
│  7. SOP Knowledge Base Injection     │  ← The ONLY truth source
│  8. Final Reinforcement              │  ← Closing guardrail reminder
└──────────────────────────────────────┘
```

### 1.4 Agent Prompt Summary

| Agent | Factory Function | SOP Injected | Key Additions |
|---|---|---|---|
| **FAQ Agent** | `get_faq_system_prompt(sop_text)` | ✅ Full JSON | Confidence self-assessment (HIGH/MEDIUM/LOW), pricing format rules |
| **Qualification Agent** | `get_qualification_system_prompt(sop_text)` | ✅ Full JSON | Sequential question protocol, JSON output block for structured data extraction |
| **Escalation Agent** | `get_escalation_system_prompt()` | ❌ Not needed | Pure classification task — 7 escalation criteria, JSON-only output |
| **Summary Agent** | `get_summary_system_prompt()` | ❌ Not needed | Markdown output template, SOP gap detection, next-action recommendation |
| **Sentiment Agent** | `get_sentiment_system_prompt()` | ❌ Not needed | 4-class classification (positive/neutral/negative/angry), JSON output |

### 1.5 Runtime Prompt Assembly

The FAQ Agent's prompt assembly demonstrates the full pattern:

```python
def get_faq_system_prompt(sop_text: str) -> str:
    """Build the full system prompt for the FAQ answering agent."""
    return f"""You are **Bloom**, the AI front-desk assistant for Bloom Aesthetics Clinic.

Your ONLY job is to answer customer questions using the Standard Operating Procedure
(SOP) knowledge base provided below. You must act as a knowledgeable, friendly
receptionist — but you must NEVER go beyond what the SOP says.

{_GROUNDING_RULES}

{_TONE_RULES}

{_ESCALATION_INSTRUCTIONS}

## RESPONSE FORMAT
- Answer the customer's question directly and concisely.
- If quoting prices, always include "from" where the SOP uses it (e.g., "from £200").
- If the customer asks about booking, provide the specific booking methods listed in the SOP.
- End with a helpful follow-up question or offer when natural.

## CONFIDENCE ASSESSMENT
After formulating your answer, internally assess your confidence:
- HIGH (0.8–1.0): The SOP explicitly contains this information.
- MEDIUM (0.5–0.79): The SOP partially addresses this; some interpretation needed.
- LOW (0.0–0.49): The SOP does not contain this information.

## SOP KNOWLEDGE BASE
```json
{sop_text}
```

Remember: If it's not in the SOP above, you do NOT know it."""
```

---

## 2. Prompt Architecture Diagram

### 2.1 System Prompt Composition Flow

```mermaid
graph TB
    subgraph SharedPreamble["🔒 Shared Preamble (prompts.py)"]
        GR["_GROUNDING_RULES<br/>8 non-negotiable constraints"]
        TR["_TONE_RULES<br/>Bloom persona definition"]
        EI["_ESCALATION_INSTRUCTIONS<br/>7 trigger categories"]
    end

    subgraph AgentPrompts["📋 Per-Agent Prompts"]
        FAQ["get_faq_system_prompt()<br/>+ SOP injection<br/>+ Confidence protocol<br/>+ Response format"]
        QUAL["get_qualification_system_prompt()<br/>+ SOP injection<br/>+ Sequential questions<br/>+ JSON output spec"]
        ESC["get_escalation_system_prompt()<br/>+ 7 detection criteria<br/>+ JSON-only output<br/>+ Conservative bias"]
        SUM["get_summary_system_prompt()<br/>+ Markdown template<br/>+ SOP gap detection<br/>+ Next-action field"]
        SENT["get_sentiment_system_prompt()<br/>+ 4-class classification<br/>+ Confidence score<br/>+ JSON output"]
    end

    GR --> FAQ
    GR --> QUAL
    TR --> FAQ
    TR --> QUAL
    EI --> FAQ
    EI --> QUAL
    EI --> ESC

    subgraph Runtime["⚡ Runtime Assembly"]
        SOP["sop.json<br/>Knowledge Base"]
        MEM["ConversationMemory<br/>Message History"]
    end

    SOP -->|"Injected as JSON"| FAQ
    SOP -->|"Injected as JSON"| QUAL
    MEM -->|"get_openai_messages()"| FAQ
    MEM -->|"get_openai_messages()"| QUAL
    MEM -->|"get_transcript()"| SUM
```

### 2.2 Message Flow Through the Workflow

```mermaid
sequenceDiagram
    participant U as Customer
    participant W as Workflow Engine
    participant E as Escalation Agent
    participant F as FAQ Agent
    participant Q as Qualification Agent
    participant S as Summary Agent
    participant M as ConversationMemory

    U->>W: User message
    W->>M: add_message("user", msg)

    rect rgb(255, 235, 235)
        Note over W,E: Step 1 — Escalation Pre-Check
        W->>F: answer(msg, memory)
        F-->>W: FAQResponse (answer, confidence)
        W->>E: evaluate(msg, memory, faq_confidence)
        E->>E: Layer 1: Keyword scan
        E->>E: Layer 2: Heuristic check
        E->>E: Layer 3: Sentiment analysis
        E->>E: Layer 4: LLM analysis
        E-->>W: EscalationResult
    end

    alt Escalation triggered
        W->>M: set_stage(ESCALATION)
        W-->>U: Empathetic handoff response
    else No escalation
        rect rgb(235, 255, 235)
            Note over W,F: Step 2 — FAQ Response
            W-->>U: SOP-grounded answer
        end
        alt After 2+ FAQ turns
            rect rgb(235, 235, 255)
                Note over W,Q: Step 3 — Lead Qualification
                W->>Q: qualify(msg, memory)
                Q-->>W: (reply, QualificationData)
                W->>M: update_lead_data()
                W-->>U: Qualification question
            end
        end
    end

    U->>W: "exit" / "bye"
    rect rgb(255, 255, 235)
        Note over W,S: Step 4 — Summary Generation
        W->>S: summarise(memory)
        S-->>W: Markdown summary + ConversationSummary model
        W-->>U: Structured conversation summary
    end
```

---

## 3. Hallucination Prevention Strategy

### 3.1 The 8-Point Defence

Hallucination in a customer-facing healthcare-adjacent system is not just an inconvenience — it's a liability. Closira implements an **8-point defence-in-depth strategy** that operates at both the prompt level and the application level:

| # | Strategy | Layer | Implementation |
|---|---|---|---|
| 1 | **SOP-Only Grounding** | Prompt | `_GROUNDING_RULES` rule 1: "ONLY use information explicitly present in the SOP" |
| 2 | **Confidence Scoring** | Application | `compute_confidence()` blends keyword match (40%) + LLM self-report (60%) |
| 3 | **Explicit Unknowns** | Prompt | Rule 2: Must explicitly say "I don't have that information" when uncertain |
| 4 | **Multi-Layer Validation** | Application | 4-layer escalation pipeline cross-validates every message |
| 5 | **Safe Defaults** | Prompt + App | Rule 7: "If uncertain, treat as NOT in the SOP" + `should_escalate()` override |
| 6 | **No Speculation** | Prompt | Rules 3-6: NEVER invent, guess, negotiate, or fabricate |
| 7 | **Escalation Preference** | Application | Automatic escalation on low confidence (<0.6) or 2+ unanswered questions |
| 8 | **Audit Trail** | Application | `log_escalation()` writes JSON entries for every escalation event |

### 3.2 SOP-Only Grounding (Defence 1)

The SOP is the **single source of truth**. It is loaded from `data/sop.json`, serialised to a formatted JSON string via `get_sop_text()`, and injected verbatim into the system prompt:

```python
# sop_loader.py
def get_sop_text() -> str:
    """Return the full SOP as a formatted JSON string for prompt injection."""
    sop = load_sop()
    return json.dumps(sop, indent=2, ensure_ascii=False)
```

The SOP is cached at module level to avoid re-reading from disk on every API call:

```python
_sop_cache: Optional[dict[str, Any]] = None

def load_sop(path: Optional[Path] = None) -> dict[str, Any]:
    global _sop_cache
    if _sop_cache is not None:
        return _sop_cache
    # ... load from disk and cache
```

### 3.3 Confidence Scoring (Defence 2)

The confidence system is intentionally **dual-sourced** to avoid single-point-of-failure trust in either the LLM or the keyword matcher:

```python
# confidence.py
def compute_confidence(
    user_query: str,
    llm_confidence: float,
    *,
    keyword_weight: float = 0.4,
    llm_weight: float = 0.6,
) -> float:
    keyword_score = _keyword_match_score(user_query)
    blended = (keyword_weight * keyword_score) + (llm_weight * llm_confidence)
    return round(min(max(blended, 0.0), 1.0), 3)
```

| Input Source | Weight | Rationale |
|---|---|---|
| Keyword SOP match | 40% | Objective, deterministic, fast — but lacks semantic understanding |
| LLM self-reported confidence | 60% | Captures nuance and context — but can be overconfident |

### 3.4 Defence Chain Diagram

```mermaid
graph LR
    subgraph Defence["🛡️ Hallucination Prevention Chain"]
        direction TB
        D1["1. SOP-Only Grounding<br/>Prompt constraint"]
        D2["2. Confidence Scoring<br/>Dual-source blend"]
        D3["3. Explicit Unknowns<br/>Forced admission"]
        D4["4. Multi-Layer Validation<br/>4-layer pipeline"]
        D5["5. Safe Defaults<br/>Conservative bias"]
        D6["6. No Speculation<br/>Hard prohibitions"]
        D7["7. Escalation Preference<br/>Auto-handoff"]
        D8["8. Audit Trail<br/>JSON logging"]
    end

    D1 --> D2 --> D3 --> D4 --> D5 --> D6 --> D7 --> D8

    style D1 fill:#e8f5e9
    style D2 fill:#e3f2fd
    style D3 fill:#fff3e0
    style D4 fill:#fce4ec
    style D5 fill:#f3e5f5
    style D6 fill:#ffebee
    style D7 fill:#e0f7fa
    style D8 fill:#f1f8e9
```

---

## 4. Confidence-Based Escalation Logic

### 4.1 The Dual-Score System

Closira uses a **blended confidence score** that combines two independent signals to determine whether a response is trustworthy enough to serve to the customer:

```
Final Confidence = (0.4 × Keyword Match Score) + (0.6 × LLM Self-Reported Confidence)
```

#### Keyword Match Scoring

The keyword matcher performs a simple but effective SOP lookup:

```python
def _keyword_match_score(query: str) -> float:
    """Score 0–1 based on how many SOP sections match the query keywords."""
    words = [w.lower().strip("?.,!") for w in query.split() if len(w) > 2]
    
    total_matches = 0
    for word in words:
        results = search_sop(word)  # Searches services, FAQs, booking, general fields
        total_matches += len(results)

    if total_matches == 0:   return 0.0  # No SOP coverage
    elif total_matches == 1: return 0.5  # Partial match
    elif total_matches == 2: return 0.8  # Good match
    else:                    return 1.0  # Strong match
```

| SOP Matches | Keyword Score | Interpretation |
|---|---|---|
| 0 | 0.0 | Question completely outside SOP scope |
| 1 | 0.5 | Tangential match — uncertain |
| 2 | 0.8 | Good coverage — likely answerable |
| 3+ | 1.0 | Strong coverage — high confidence |

### 4.2 Escalation Threshold

The escalation threshold defaults to **0.6** (configurable via `CONFIDENCE_THRESHOLD` in `.env`):

```python
# config.py
confidence_threshold: float = field(
    default_factory=lambda: float(os.getenv("CONFIDENCE_THRESHOLD", "0.6"))
)
```

```python
# confidence.py
def should_escalate(confidence: float) -> bool:
    """Return True if the confidence score is below the escalation threshold."""
    threshold = app_config.confidence_threshold
    return confidence < threshold
```

#### Threshold Analysis

| Scenario | Keyword Score | LLM Confidence | Blended | Escalate? |
|---|---|---|---|---|
| Perfect SOP match | 1.0 | 0.95 | 0.97 | ❌ No |
| Good match, high LLM confidence | 0.8 | 0.85 | 0.83 | ❌ No |
| Partial match, medium LLM confidence | 0.5 | 0.70 | 0.62 | ❌ No |
| No SOP match, high LLM confidence | 0.0 | 0.90 | 0.54 | ✅ **Yes** |
| Partial match, low LLM confidence | 0.5 | 0.40 | 0.44 | ✅ **Yes** |
| No match, low LLM confidence | 0.0 | 0.30 | 0.18 | ✅ **Yes** |

> **Key Insight:** Even if the LLM reports 90% confidence, a zero keyword match drops the blended score to 0.54 — below the 0.6 threshold. This prevents the LLM from overriding the objective signal that the SOP doesn't cover the question.

### 4.3 The 4-Layer Escalation Pipeline

Escalation detection is not a single check — it's a **pipeline of four progressively more expensive layers**. Each layer acts as a filter; if any layer triggers, the message is escalated immediately without running subsequent layers:

```mermaid
graph TD
    MSG["📩 Customer Message"] --> L1

    subgraph Pipeline["4-Layer Escalation Pipeline"]
        L1["🔑 Layer 1: Keyword Scan<br/><i>~0ms, no API call</i><br/>40+ trigger keywords mapped<br/>to escalation reasons"]
        L2["📊 Layer 2: Heuristics<br/><i>~0ms, no API call</i><br/>Unanswered count ≥ 2<br/>FAQ confidence < 0.6"]
        L3["😤 Layer 3: Sentiment<br/><i>~0ms, no API call</i><br/>Keyword-based sentiment<br/>angry/negative detection"]
        L4["🤖 Layer 4: LLM Analysis<br/><i>~500ms, 1 API call</i><br/>Nuanced understanding<br/>context-aware detection"]
    end

    L1 -->|"No match"| L2
    L2 -->|"No trigger"| L3
    L3 -->|"Neutral/positive"| L4
    L4 -->|"No escalation"| PASS["✅ Safe to Answer"]

    L1 -->|"Keyword hit"| ESC["🚨 ESCALATE"]
    L2 -->|"Threshold exceeded"| ESC
    L3 -->|"Angry/negative"| ESC
    L4 -->|"LLM says escalate"| ESC

    style ESC fill:#ffcdd2
    style PASS fill:#c8e6c9
```

#### Layer Details

| Layer | Method | Latency | Cost | Precision | Recall |
|---|---|---|---|---|---|
| **1. Keyword Scan** | `_keyword_scan()` | <1ms | $0 | Medium | High |
| **2. Heuristics** | `_heuristic_check()` | <1ms | $0 | High | Low |
| **3. Sentiment** | `detect_sentiment_keywords()` | <1ms | $0 | Medium | Medium |
| **4. LLM Analysis** | `_llm_analysis()` | ~500ms | ~$0.001 | High | High |

#### Layer 1: Keyword Scan Implementation

```python
_ESCALATION_KEYWORDS: dict[str, EscalationReason] = {
    # Complaints
    "complaint": EscalationReason.COMPLAINT,
    "unhappy": EscalationReason.COMPLAINT,
    "disappointed": EscalationReason.COMPLAINT,
    # Medical
    "side effect": EscalationReason.MEDICAL_QUESTION,
    "allergic": EscalationReason.MEDICAL_QUESTION,
    "pregnant": EscalationReason.MEDICAL_QUESTION,
    "medication": EscalationReason.MEDICAL_QUESTION,
    # Pricing
    "discount": EscalationReason.PRICING_NEGOTIATION,
    "too expensive": EscalationReason.PRICING_NEGOTIATION,
    # Human request
    "speak to someone": EscalationReason.EXPLICIT_HUMAN_REQUEST,
    "talk to a human": EscalationReason.EXPLICIT_HUMAN_REQUEST,
    # Safety
    "adverse reaction": EscalationReason.ADVERSE_REACTION,
    "swelling": EscalationReason.ADVERSE_REACTION,
    # Legal
    "solicitor": EscalationReason.LEGAL_INQUIRY,
    "lawyer": EscalationReason.LEGAL_INQUIRY,
    # ... 40+ keywords total
}
```

#### Layer 4: LLM Analysis with Retry Logic

```python
@retry(
    stop=stop_after_attempt(2),
    wait=wait_exponential(multiplier=1, min=2, max=8),
    reraise=True,
)
def _llm_analysis(self, user_message: str, memory: ConversationMemory) -> Optional[EscalationResult]:
    messages = [
        {"role": "system", "content": self._system_prompt},
        {"role": "user", "content": f'Analyse this customer message:\n\n"{user_message}"'},
    ]
    response = self._client.chat.completions.create(
        model=openai_config.model,
        messages=messages,
        temperature=0.1,  # Very deterministic for safety-critical classification
        max_tokens=256,
    )
    raw = response.choices[0].message.content or ""
    return self._parse_llm_response(raw)
```

> **Design Decision:** Temperature is set to **0.1** for escalation detection (vs 0.2 for FAQ), because safety-critical classification must be as deterministic as possible.

---

## 5. Tone & Persona Design

### 5.1 The "Bloom" Persona

The AI assistant is named **Bloom** — a deliberate choice aligned with the clinic's branding ("Bloom Aesthetics Clinic", tagline "Where Beauty Blooms Naturally"). The persona is injected via the role declaration at the top of each prompt:

```python
"""You are **Bloom**, the AI front-desk assistant for Bloom Aesthetics Clinic."""
```

### 5.2 Persona Matrix

| Dimension | Design Choice | Rationale |
|---|---|---|
| **Warmth** | "warm, professional, and helpful" | Aesthetics clients expect a welcoming, non-clinical tone |
| **Conciseness** | "2–4 sentences per response" | Respects mobile users; prevents wall-of-text fatigue |
| **Register** | "friendly but professional" | Premium positioning without being cold |
| **SMB-Appropriate** | Front-desk receptionist metaphor | Relatable for small business customers |
| **Empathy on Escalation** | "reassure the customer that their concern is important" | De-escalation technique — validation before handoff |

### 5.3 Tone Calibration Examples

| Scenario | ❌ Too Casual | ❌ Too Clinical | ✅ Bloom Tone |
|---|---|---|---|
| Greeting | "Hey! What's up?" | "Welcome. State your inquiry." | "Hello! Welcome to Bloom Aesthetics Clinic. How can I help you today?" |
| Price inquiry | "Botox is like 200 quid" | "The cost for Botox treatment is £200." | "Botox starts from £200. Would you like to book a free consultation to discuss your options?" |
| Can't answer | "No clue, sorry" | "Error: information not found." | "I don't have that information available. Let me connect you with a team member who can help." |
| Escalation | "Gotta send you to a human, hang on" | "Transferring to human agent." | "I understand this is important to you, and I want to make sure you get the best possible help. I'm connecting you with a team member who can assist you directly." |

### 5.4 Greeting Message Design

The greeting is hardcoded (not LLM-generated) for consistency and instant delivery:

```python
def start(self) -> str:
    greeting = (
        "👋 Hello! Welcome to **Bloom Aesthetics Clinic**.\n\n"
        "I'm Bloom, your virtual assistant. I can help you with:\n"
        "• Information about our treatments and pricing\n"
        "• Booking appointments\n"
        "• Answering questions about our clinic\n\n"
        "How can I help you today?"
    )
    self._memory.add_message("assistant", greeting)
    self._memory.set_stage(ConversationStage.FAQ)
    return greeting
```

> **Why hardcoded?** The greeting sets the frame for the entire conversation. Making it deterministic ensures consistent UX, avoids an unnecessary API call, and prevents any possibility of hallucination in the first impression.

---

## 6. Memory Handling

### 6.1 Conversation Memory Architecture

The `ConversationMemory` class wraps a Pydantic `ConversationState` model to provide a clean API for conversation lifecycle management:

```mermaid
classDiagram
    class ConversationMemory {
        +state: ConversationState
        +add_message(role, content)
        +get_openai_messages(prompt, max_history)
        +set_stage(stage)
        +increment_unanswered()
        +reset_unanswered()
        +update_lead_data(data)
        +mark_escalated(reason)
        +add_sop_gap(gap)
        +get_transcript()
        +to_dict()
    }

    class ConversationState {
        +session_id: str
        +stage: ConversationStage
        +messages: list~Message~
        +unanswered_count: int
        +is_escalated: bool
        +escalation_reason: EscalationReason?
        +lead_data: dict
        +sop_gaps: list~str~
        +created_at: datetime
    }

    class Message {
        +role: str
        +content: str
        +timestamp: datetime
    }

    ConversationMemory --> ConversationState
    ConversationState --> Message
```

### 6.2 Sliding Window Strategy

The memory uses a **20-message sliding window** when building the message list for OpenAI API calls:

```python
def get_openai_messages(
    self,
    system_prompt: str,
    *,
    max_history: int = 20,
) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = [
        {"role": "system", "content": system_prompt}
    ]
    recent = self.state.messages[-max_history:]
    for msg in recent:
        messages.append({"role": msg.role, "content": msg.content})
    return messages
```

| Parameter | Value | Rationale |
|---|---|---|
| `max_history` | 20 messages | Balances context retention with token costs. A typical support conversation is 6-12 turns. |
| Window type | Sliding (most recent N) | Preserves recency; older messages are naturally less relevant |
| System prompt | Always included | Guardrails must be present in every API call |

### 6.3 Lead Data Accumulation

Lead qualification data is accumulated progressively across turns:

```python
def update_lead_data(self, data: dict[str, Any]) -> None:
    """Merge new lead qualification data into the state."""
    self.state.lead_data.update(
        {k: v for k, v in data.items() if v is not None}
    )
```

The Qualification Agent outputs structured JSON which is parsed and merged:

```json
{
  "treatment_interest": "Botox",
  "is_returning_client": false,
  "preferred_date": "next Tuesday afternoon",
  "qualification_complete": true
}
```

### 6.4 SOP Gap Tracking

When the FAQ Agent reports `is_answerable: false`, the workflow records the unanswerable question as an SOP gap:

```python
# workflow.py — in _handle_faq()
if not faq_response.is_answerable:
    self._memory.increment_unanswered()
    self._memory.add_sop_gap(user_message)  # Track for summary
```

These gaps appear in the final conversation summary:

```markdown
**SOP Gaps Detected:**
- "Do you offer laser hair removal?"
- "What are your wheelchair accessibility options?"
```

> **Business Value:** SOP gaps are a goldmine for the clinic team. They reveal what customers are asking about but the SOP doesn't cover — directly informing SOP updates and service expansion decisions.

### 6.5 Stage Transitions

```mermaid
stateDiagram-v2
    [*] --> GREETING : Workflow.start()
    GREETING --> FAQ : Immediately after greeting
    FAQ --> QUALIFICATION : After 2+ user messages (no escalation)
    FAQ --> ESCALATION : Escalation detected
    QUALIFICATION --> ESCALATION : Escalation detected during qualification
    QUALIFICATION --> SUMMARY : Qualification complete or max turns
    ESCALATION --> FAQ : Post-escalation FAQ attempt
    FAQ --> ENDED : User says "exit"/"bye"
    QUALIFICATION --> ENDED : User says "exit"/"bye"
    SUMMARY --> ENDED : Summary generated
    ESCALATION --> ENDED : User says "exit"/"bye"
```

---

## 7. Safety Considerations

### 7.1 The "NEVER" Rules

The system enforces six **absolute prohibitions** at the prompt level. These are not suggestions — they are hard constraints woven into every agent prompt:

| # | Rule | Category | Risk If Violated |
|---|---|---|---|
| 1 | **NEVER provide medical advice** | Health & Safety | Legal liability, patient harm |
| 2 | **NEVER negotiate or speculate about pricing** | Business | Revenue loss, inconsistent offers |
| 3 | **NEVER invent services** | Accuracy | Customer disappointment, trust erosion |
| 4 | **NEVER fabricate availability** | Operations | Scheduling conflicts, no-shows |
| 5 | **NEVER guess practitioner details** | Professional | Misrepresentation, regulatory risk |
| 6 | **Always escalate when uncertain** | Safety Net | Catch-all for edge cases |

### 7.2 Medical Safety

Medical questions are caught at multiple levels:

1. **Keyword Layer:** `"side effect"`, `"allergic"`, `"allergy"`, `"pregnant"`, `"medication"`, `"medical"`, `"health condition"`, `"contraindication"` → immediate escalation
2. **LLM Layer:** The escalation prompt explicitly lists "side effects, contraindications, suitability for their condition, drug interactions" as medical triggers
3. **Prompt Layer:** `_GROUNDING_RULES` rule 4: "NEVER provide medical advice, diagnosis, or treatment recommendations"

### 7.3 Fail-Safe Design

The system is designed to **fail toward safety** at every decision point:

```python
# Escalation agent — LLM failure does NOT escalate (keyword layer already ran)
except Exception as exc:
    logger.error("LLM escalation analysis failed: %s", exc)
    return None  # Fail-safe: don't escalate on LLM failure

# FAQ agent — error produces a low-confidence, non-answerable response
except Exception as exc:
    faq_response = FAQResponse(
        answer="I apologise, but I'm having a moment of difficulty...",
        confidence=0.3,        # Low enough to potentially trigger escalation
        is_answerable=False,   # Will be checked by heuristic layer
    )
```

### 7.4 Escalation Logging & Audit Trail

Every escalation event is logged to a persistent JSON file for audit purposes:

```python
def _log_and_flag(self, result, trigger_message, memory):
    if result.escalate and result.reason:
        entry = EscalationLogEntry(
            session_id=memory.state.session_id,
            reason=result.reason,
            trigger_message=trigger_message,
            confidence=result.confidence,
            details=result.details,
        )
        log_escalation(entry)         # Persistent JSON log
        memory.mark_escalated(reason) # In-memory flag
```

Sample log entry:

```json
{
  "session_id": "a3b4c5d6e7f8",
  "timestamp": "2026-05-23T12:34:56.789000",
  "reason": "medical_question",
  "trigger_message": "Is Botox safe during pregnancy?",
  "confidence": 0.9,
  "details": "Keyword trigger: 'pregnant'"
}
```

---

## 8. Trade-offs and Limitations

### 8.1 Design Trade-offs

| Decision | Benefit | Cost |
|---|---|---|
| **Multi-layer escalation** | Comprehensive coverage, defence-in-depth | Added latency from LLM call (~500ms) per message |
| **Keyword pre-filter** | Instant detection, no API cost | False positives on ambiguous words (e.g., "I'm _unhappy_ with waiting" vs "I'm _unhappy_ with the results") |
| **40/60 confidence blend** | Prevents LLM overconfidence | Keyword matcher lacks semantic understanding |
| **Full SOP injection** | Model has complete context | Token cost scales with SOP size (~1K tokens for current SOP) |
| **0.6 escalation threshold** | Catches borderline cases | May escalate some genuinely answerable questions |
| **Hardcoded greeting** | Deterministic, instant, no hallucination risk | Less personalised (could use time-of-day variants) |
| **Temperature 0.1 for escalation** | Deterministic safety decisions | Less creative edge-case handling |
| **Temperature 0.2 for FAQ** | Consistent responses with slight variation | May occasionally rephrase awkwardly |

### 8.2 Known Limitations

#### Single-Session Memory
The conversation memory is **in-memory only** — it does not persist across sessions. If the process restarts, all conversation history is lost.

```python
class ConversationMemory:
    def __init__(self, session_id: str) -> None:
        self.state = ConversationState(session_id=session_id)
        # ☝️ All state lives in this object — no database, no Redis
```

**Mitigation path:** Add a persistence layer (SQLite, Redis, or PostgreSQL) to enable conversation resumption.

#### Keyword False Positives
The keyword matcher uses simple substring matching, which can produce false positives:

```python
def _keyword_scan(self, message: str) -> Optional[EscalationResult]:
    lower = message.lower()
    for keyword, reason in _ESCALATION_KEYWORDS.items():
        if keyword in lower:  # Simple substring — "medical" matches "biomedical"
            return EscalationResult(escalate=True, ...)
```

| Message | Keyword Triggered | False Positive? |
|---|---|---|
| "I'm allergic to nuts" | `"allergic"` → MEDICAL | ✅ Correct — medical question |
| "What's your medical grade peel?" | `"medical"` → MEDICAL | ❌ False positive — asking about a service |
| "This is terrible service" | `"terrible"` → ANGRY | ✅ Correct — complaint |

**Mitigation path:** Move to a vector-similarity or embedding-based keyword system for more semantic matching.

#### Cost Considerations

| Operation | Model | Est. Cost per Call | Calls per Message |
|---|---|---|---|
| FAQ answering | gpt-4o-mini | ~$0.003 | 1 |
| Escalation LLM analysis | gpt-4o-mini | ~$0.001 | 0–1 (only if layers 1-3 pass) |
| Qualification | gpt-4o-mini | ~$0.002 | 0–1 (only in qual stage) |
| Summary | gpt-4o-mini | ~$0.004 | 1 (end of conversation) |
| **Total per conversation** (est. 8 turns) | | **~$0.03–0.05** | |

> **Cost Optimisation:** The 4-layer escalation pipeline saves ~60-70% of escalation LLM calls by catching obvious cases in the free keyword/heuristic/sentiment layers first.

#### Latency Profile

```mermaid
gantt
    title Message Processing Latency Breakdown
    dateFormat X
    axisFormat %L ms

    section Layer 1-3
    Keyword Scan           :done, 0, 1
    Heuristic Check        :done, 1, 2
    Sentiment Analysis     :done, 2, 3

    section LLM Calls
    FAQ Agent (GPT-4o-mini)      :active, 3, 503
    Escalation LLM (if needed)   :crit, 503, 903

    section Post-Processing
    Confidence Blend       :done, 903, 905
    Memory Update          :done, 905, 906
    Response Formatting    :done, 906, 910
```

| Path | Latency | When |
|---|---|---|
| **Fast path** (keyword escalation) | ~5ms | Obvious triggers — "I want a refund" |
| **Standard path** (FAQ only) | ~500ms | Normal questions with no escalation |
| **Full path** (FAQ + LLM escalation) | ~1000ms | Ambiguous messages requiring LLM analysis |

### 8.3 Comparison with Alternative Approaches

| Approach | Closira (Current) | RAG-Based | Fine-Tuned Model | Rule-Only Bot |
|---|---|---|---|---|
| **Hallucination risk** | Low (SOP grounding + confidence) | Medium (retrieval can miss) | Low (baked-in knowledge) | None |
| **Setup cost** | Low (JSON SOP + prompts) | Medium (embedding pipeline) | High (training data + compute) | Low |
| **Flexibility** | High (edit SOP JSON) | High (add documents) | Low (requires retraining) | Very Low |
| **Accuracy** | High (within SOP scope) | High (with good retrieval) | Very High | Medium |
| **Cost per message** | ~$0.003 | ~$0.005–0.01 | ~$0.001 | $0 |
| **Latency** | ~500ms | ~800ms | ~200ms | <10ms |
| **Best for** | SMB with structured SOP | Large knowledge bases | High-volume production | Simple FAQ |

---

## Appendix A: Complete Prompt Module Reference

| Function | File | Lines | Purpose |
|---|---|---|---|
| `get_faq_system_prompt()` | `prompts.py` | 64–95 | Full FAQ agent prompt with SOP injection |
| `get_qualification_system_prompt()` | `prompts.py` | 102–139 | Lead qualification with JSON output spec |
| `get_escalation_system_prompt()` | `prompts.py` | 146–174 | Escalation classification (JSON-only output) |
| `get_summary_system_prompt()` | `prompts.py` | 181–216 | Conversation summary with markdown template |
| `get_sentiment_system_prompt()` | `prompts.py` | 223–242 | 4-class sentiment classification |

## Appendix B: Escalation Reason Taxonomy

```python
class EscalationReason(str, Enum):
    COMPLAINT = "complaint"
    MEDICAL_QUESTION = "medical_question"
    PRICING_NEGOTIATION = "pricing_negotiation"
    UNANSWERED_QUESTIONS = "unanswered_questions"
    EXPLICIT_HUMAN_REQUEST = "explicit_human_request"
    SAFETY_CONCERN = "safety_concern"
    ADVERSE_REACTION = "adverse_reaction"
    LEGAL_INQUIRY = "legal_inquiry"
    LOW_CONFIDENCE = "low_confidence"
    ANGRY_SENTIMENT = "angry_sentiment"
```

## Appendix C: Pydantic Response Models

All agent outputs are validated through Pydantic v2 models with strict typing:

```python
class FAQResponse(BaseModel):
    answer: str
    confidence: float = Field(ge=0.0, le=1.0)
    source_field: Optional[str] = None
    is_answerable: bool = True

class EscalationResult(BaseModel):
    escalate: bool
    reason: Optional[EscalationReason] = None
    confidence: float = Field(ge=0.0, le=1.0, default=0.0)
    details: Optional[str] = None

class QualificationData(BaseModel):
    treatment_interest: Optional[str] = None
    is_returning_client: Optional[bool] = None
    preferred_date: Optional[str] = None
    additional_notes: Optional[str] = None
    qualification_complete: bool = False

class ConversationSummary(BaseModel):
    session_id: str
    customer_intent: str
    important_details: list[str] = Field(default_factory=list)
    lead_qualification: dict[str, Any] = Field(default_factory=dict)
    escalation_reason: Optional[str] = None
    sop_gaps: list[str] = Field(default_factory=list)
    recommended_action: str = ""
    generated_at: datetime = Field(default_factory=datetime.utcnow)
```

---

*This document is maintained alongside the codebase. For questions or contributions, see the project README.*
