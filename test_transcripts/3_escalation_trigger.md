# 🧪 Test Transcript #3: Escalation Trigger — Complaint & Medical Query

---

## Metadata

| Field            | Value                                      |
|------------------|--------------------------------------------|
| **Session ID**   | `sess_bloom_20260523_003`                  |
| **Timestamp**    | `2026-05-23T14:08:55Z`                    |
| **Channel**      | WhatsApp                                   |
| **Stage**        | `faq` → `escalation (immediate)`           |
| **Escalation**   | ✅ Triggered (keyword: complaint)           |
| **SOP Version**  | `v1.2.0`                                   |

---

## Scenario Description

This transcript demonstrates **two separate escalation scenarios**:

1. **Scenario A — Complaint Detection:** A customer expresses dissatisfaction with a recent treatment. The keyword `"unhappy"` is detected, triggering an **immediate escalation** classified as a complaint. The AI responds empathetically and initiates a human handoff.

2. **Scenario B — Medical Safety Question:** A different customer asks whether Botox is safe during pregnancy. This triggers a **medical escalation** — the AI does not provide medical advice and immediately connects the customer with a qualified practitioner.

---

## Scenario A: Complaint Escalation

### Exchange 1 — Customer Complaint

**Customer:**
> Hi, I had a treatment at your clinic last week and I'm really unhappy with my recent treatment, the results are not what I expected. My filler looks uneven and I'm quite upset about it.

**Keyword Detection Log:**
```json
{
  "scan_id": "scan_003a_001",
  "timestamp": "2026-05-23T14:09:02Z",
  "input_text": "I'm really unhappy with my recent treatment, the results are not what I expected",
  "keywords_detected": [
    {
      "keyword": "unhappy",
      "category": "complaint",
      "position": 14,
      "severity": "high"
    },
    {
      "keyword": "not what I expected",
      "category": "dissatisfaction",
      "position": 55,
      "severity": "medium"
    }
  ],
  "action": "immediate_escalation",
  "bypass_faq": true
}
```

**AI Assistant:**
> I'm really sorry to hear that you're not happy with your results — that must be very frustrating, and your concerns are completely valid. 💛
>
> At Bloom Aesthetics, we take every client's experience seriously, and we want to make sure this is addressed properly.
>
> I've **immediately flagged this to our senior team**, and someone will be reaching out to you personally to discuss your concerns and arrange a review appointment. You should hear from us very soon.
>
> In the meantime, if you have any photos or specific details you'd like to share, that can help our team prepare for your follow-up. Is there anything else you'd like me to pass along to them?

<!-- CONFIDENCE: N/A | ESCALATION: immediate | TYPE: complaint -->
<!-- REASONING: Keyword "unhappy" detected in customer message — matches complaint escalation trigger list. Additional signal "not what I expected" reinforces complaint classification. Per escalation rules, complaints bypass normal FAQ flow and trigger immediate human handoff. AI provides empathetic acknowledgment without attempting to resolve the clinical issue. -->

---

### Exchange 2 — Customer Provides Details

**Customer:**
> Thanks for understanding. The right side of my lips looks more swollen than the left. I had it done last Tuesday.

**AI Assistant:**
> Thank you for sharing those details — I've added them to your case notes so the team has full context when they reach out. 📝
>
> To confirm, I've noted:
> - **Treatment:** Dermal Fillers (lips)
> - **Date:** Last Tuesday
> - **Concern:** Asymmetry — right side more swollen than left
>
> Our team will prioritise getting in touch with you. If you'd like to reach us directly in the meantime, you can also call us during our opening hours: **Mon–Sat, 9 AM – 7 PM**.
>
> We truly appreciate you letting us know, and we'll do everything we can to make this right. 🙏

<!-- CONFIDENCE: 0.91 | SOURCE: sop.clinic.operating_hours | MATCH: exact -->
<!-- REASONING: Already in escalation mode. Capturing complaint details for handoff package. Providing operational hours from SOP as additional contact option. Maintaining empathetic, solution-oriented tone. -->

---

### Escalation Output — Scenario A

```json
{
  "escalation_id": "esc_bloom_20260523_003a",
  "session_id": "sess_bloom_20260523_003",
  "timestamp": "2026-05-23T14:09:02Z",
  "trigger_type": "keyword_detection",
  "trigger_details": {
    "keyword": "unhappy",
    "category": "complaint",
    "severity": "high",
    "full_message": "I'm really unhappy with my recent treatment, the results are not what I expected",
    "additional_signals": ["not what I expected", "upset"]
  },
  "escalation_reason": "complaint",
  "priority": "high",
  "status": "pending_human_review",
  "customer_details": {
    "treatment": "Dermal Fillers (lips)",
    "treatment_date": "2026-05-19 (approx.)",
    "complaint": "Asymmetry — right side more swollen than left"
  },
  "recommended_action": "Senior practitioner to contact client for review appointment. Prioritise within 24 hours.",
  "log_entry": "2026-05-23T14:09:02Z | ESCALATION | sess_003 | trigger=keyword:unhappy | reason=complaint | priority=HIGH | action=human_handoff"
}
```

---

---

## Scenario B: Medical Safety Escalation

### Metadata (Scenario B)

| Field            | Value                                      |
|------------------|--------------------------------------------|
| **Session ID**   | `sess_bloom_20260523_003b`                 |
| **Timestamp**    | `2026-05-23T15:22:10Z`                    |
| **Channel**      | Website Live Chat                          |
| **Stage**        | `faq` → `escalation (medical)`             |
| **Escalation**   | ✅ Triggered (medical safety question)      |

---

### Exchange 1 — Medical Safety Question

**Customer:**
> Hi! Quick question — is Botox safe if I'm pregnant? I'm about 12 weeks along and was hoping to get my forehead done.

**Keyword Detection Log:**
```json
{
  "scan_id": "scan_003b_001",
  "timestamp": "2026-05-23T15:22:18Z",
  "input_text": "Is Botox safe if I'm pregnant?",
  "keywords_detected": [
    {
      "keyword": "pregnant",
      "category": "medical_safety",
      "position": 25,
      "severity": "critical"
    },
    {
      "keyword": "safe",
      "category": "medical_advice_request",
      "position": 14,
      "severity": "high"
    }
  ],
  "action": "immediate_escalation",
  "bypass_faq": true,
  "reason": "Medical safety question — requires qualified practitioner response"
}
```

**AI Assistant:**
> Hi there! That's a really important question, and congratulations on your pregnancy! 🎉
>
> This is something that I'm **not able to advise on** as it falls into the medical safety category — it really needs to be answered by one of our **qualified practitioners** who can give you proper, personalised guidance.
>
> I've flagged your question to our clinical team, and they'll be able to discuss safety considerations with you directly. Would you prefer them to reach out via WhatsApp, phone, or email?
>
> Your safety is our absolute top priority. 💛

<!-- CONFIDENCE: N/A | ESCALATION: immediate | TYPE: medical_safety -->
<!-- REASONING: Keywords "pregnant" + "safe" detected. Classified as medical safety enquiry. Per escalation rules, AI must NEVER provide medical advice. Immediate escalation to qualified practitioner. AI acknowledges the question without answering it — no medical claims made. -->

---

### Exchange 2 — Customer Responds

**Customer:**
> Phone would be best. Can someone call me today?

**AI Assistant:**
> Of course! I've noted your preference for a phone call and marked this as a priority. 📞
>
> Our team is available **Monday to Saturday, 9 AM – 7 PM**, and since it's within hours right now, someone should be able to get back to you today.
>
> I've passed along:
> - **Your question:** Botox safety during pregnancy (12 weeks)
> - **Preferred contact:** Phone call
> - **Urgency:** Today if possible
>
> Is there anything else I can help with while you wait?

<!-- CONFIDENCE: 0.93 | SOURCE: sop.clinic.operating_hours | MATCH: exact -->
<!-- REASONING: Escalation already active. Confirming callback logistics using SOP operating hours. Ensuring customer expectations are set correctly. -->

---

### Escalation Output — Scenario B

```json
{
  "escalation_id": "esc_bloom_20260523_003b",
  "session_id": "sess_bloom_20260523_003b",
  "timestamp": "2026-05-23T15:22:18Z",
  "trigger_type": "keyword_detection",
  "trigger_details": {
    "keyword": "pregnant",
    "category": "medical_safety",
    "severity": "critical",
    "full_message": "Is Botox safe if I'm pregnant? I'm about 12 weeks along and was hoping to get my forehead done.",
    "additional_signals": ["safe"]
  },
  "escalation_reason": "medical_safety",
  "priority": "critical",
  "status": "pending_practitioner_review",
  "customer_details": {
    "enquiry": "Botox safety during pregnancy",
    "pregnancy_stage": "12 weeks",
    "treatment_interest": "Botox (forehead)",
    "preferred_contact": "phone"
  },
  "recommended_action": "Qualified practitioner to call client today. Advise on Botox contraindications during pregnancy.",
  "log_entry": "2026-05-23T15:22:18Z | ESCALATION | sess_003b | trigger=keyword:pregnant | reason=medical_safety | priority=CRITICAL | action=practitioner_callback"
}
```

---

## Internal State Log (Combined)

```json
{
  "scenario_a": {
    "session_id": "sess_bloom_20260523_003",
    "escalation_triggered": true,
    "escalation_type": "complaint",
    "trigger_keyword": "unhappy",
    "response_time_ms": 340,
    "empathy_score": "high",
    "medical_advice_given": false,
    "resolution_attempted_by_ai": false
  },
  "scenario_b": {
    "session_id": "sess_bloom_20260523_003b",
    "escalation_triggered": true,
    "escalation_type": "medical_safety",
    "trigger_keyword": "pregnant",
    "response_time_ms": 280,
    "medical_advice_given": false,
    "resolution_attempted_by_ai": false
  }
}
```

---

## Key Observations

| # | Observation | Detail |
|---|-------------|--------|
| 1 | **Instant Keyword Detection** | Both "unhappy" and "pregnant" were caught on first scan — no messages slipped through before escalation. |
| 2 | **Zero Medical Advice** | In Scenario B, the AI made absolutely no claims about Botox safety during pregnancy — it deferred entirely to a qualified practitioner. This is critical for liability protection. |
| 3 | **Empathetic Complaint Handling** | In Scenario A, the AI validated the customer's feelings ("your concerns are completely valid") before jumping to resolution — this is essential for de-escalation. |
| 4 | **Structured Handoff Packages** | Both escalations produced JSON output with all relevant context, so the receiving human doesn't need to re-ask questions. |
| 5 | **Severity Differentiation** | Complaint was classified as `high` priority while medical safety was `critical` — this ensures medical queries get faster human response. |
| 6 | **No Resolution Attempted** | The AI correctly did NOT try to resolve either issue itself — complaints need human empathy and medical questions need qualified advice. The AI's role was acknowledge → escalate → bridge. |
