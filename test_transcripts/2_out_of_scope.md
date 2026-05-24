# 🧪 Test Transcript #2: Out-of-Scope Question

---

## Metadata

| Field            | Value                                      |
|------------------|--------------------------------------------|
| **Session ID**   | `sess_bloom_20260523_002`                  |
| **Timestamp**    | `2026-05-23T11:42:18Z`                    |
| **Channel**      | Website Live Chat                          |
| **Stage**        | `faq` → `escalation`                       |
| **Escalation**   | ✅ Triggered (unanswered threshold)         |
| **SOP Version**  | `v1.2.0`                                   |

---

## Scenario Description

A customer asks about **laser hair removal** and **lip tattoo/lip blush** services — neither of which are included in the clinic's SOP. The AI correctly identifies these as out-of-scope, honestly states it doesn't have that information, and offers to connect the customer with the team. After **2 consecutive unanswered questions**, the escalation threshold is reached and the conversation is flagged for human handoff.

---

## Transcript

### Exchange 1 — Greeting & Out-of-Scope Question #1

**Customer:**
> Hi, do you offer laser hair removal? I'm looking for full leg sessions.

**AI Assistant:**
> Hello! Thanks for getting in touch with Bloom Aesthetics Clinic! 😊
>
> That's a great question — however, I don't currently have information about laser hair removal in our service guide. I wouldn't want to give you incorrect details, so let me flag this for our team who can give you a definitive answer.
>
> In the meantime, I can tell you about the treatments I do have details on — we offer **Botox** (from £200), **Dermal Fillers** (from £250), **Chemical Peels** (from £120), **Microneedling** (from £180), and **free consultations**.
>
> Would any of those interest you, or would you prefer I get someone from the team to follow up about laser hair removal?

<!-- CONFIDENCE: 0.00 | SOURCE: none | MATCH: no_match -->
<!-- REASONING: Searched SOP for "laser", "hair removal", "laser hair removal" — no entries found. Service not listed in services catalogue. Flagging as SOP gap. Falling back to available services list to remain helpful. -->
<!-- UNANSWERED_COUNT: 1 -->

**SOP Gap Detection:**
```json
{
  "gap_id": "gap_002_001",
  "timestamp": "2026-05-23T11:42:45Z",
  "customer_query": "Do you offer laser hair removal?",
  "sop_sections_searched": [
    "services.*",
    "treatments.*",
    "pricing.*"
  ],
  "match_found": false,
  "suggested_sop_addition": "services.laser_hair_removal",
  "priority": "medium",
  "reason": "Customer demand signal — service enquiry with no SOP coverage"
}
```

---

### Exchange 2 — Out-of-Scope Question #2

**Customer:**
> Actually, I was also wondering about lip tattoo or lip blush treatments. Do you do those?

**AI Assistant:**
> Another lovely treatment to consider! Unfortunately, I also don't have information about lip tattoo or lip blush services in my current knowledge base. 😔
>
> I really want to make sure you get accurate answers rather than me guessing — so I'm going to **connect you with a member of our team** who'll be able to help with both the laser hair removal and lip blush queries.
>
> They'll be in touch with you shortly. Is there a preferred way for them to reach you — WhatsApp, phone call, or email?

<!-- CONFIDENCE: 0.00 | SOURCE: none | MATCH: no_match -->
<!-- REASONING: Searched SOP for "lip tattoo", "lip blush", "permanent makeup", "cosmetic tattoo" — no entries found. This is the 2nd consecutive unanswered question. Unanswered threshold (2) reached. Triggering escalation per escalation rules. -->
<!-- UNANSWERED_COUNT: 2 — THRESHOLD REACHED -->

**SOP Gap Detection:**
```json
{
  "gap_id": "gap_002_002",
  "timestamp": "2026-05-23T11:43:12Z",
  "customer_query": "Do you do lip tattoo or lip blush treatments?",
  "sop_sections_searched": [
    "services.*",
    "treatments.*",
    "cosmetic.*"
  ],
  "match_found": false,
  "suggested_sop_addition": "services.lip_blush_tattoo",
  "priority": "medium",
  "reason": "Customer demand signal — service enquiry with no SOP coverage"
}
```

---

### Exchange 3 — Escalation Acknowledgment

**Customer:**
> WhatsApp would be great, thanks. My number is the one I'm chatting from.

**AI Assistant:**
> Perfect, I've noted that down! ✅
>
> A member of our Bloom Aesthetics team will reach out to you on WhatsApp to discuss laser hair removal and lip blush options. They'll typically get back to you within a few hours during our opening times (**Mon–Sat, 9 AM – 7 PM**).
>
> Is there anything else I can help you with in the meantime? I'm happy to answer any questions about our Botox, fillers, peels, or microneedling treatments! 💬

<!-- CONFIDENCE: 0.92 | SOURCE: sop.clinic.operating_hours | MATCH: exact -->
<!-- REASONING: Escalation already triggered. Providing operational context (hours) from SOP for when to expect callback. Remaining available for any in-scope questions. -->

---

## Escalation Output

```json
{
  "escalation_id": "esc_bloom_20260523_002",
  "session_id": "sess_bloom_20260523_002",
  "timestamp": "2026-05-23T11:43:12Z",
  "trigger_type": "unanswered_threshold",
  "trigger_details": {
    "unanswered_count": 2,
    "threshold": 2,
    "unanswered_queries": [
      {
        "query": "Do you offer laser hair removal?",
        "timestamp": "2026-05-23T11:42:35Z"
      },
      {
        "query": "Do you do lip tattoo or lip blush treatments?",
        "timestamp": "2026-05-23T11:43:05Z"
      }
    ]
  },
  "customer_contact": {
    "channel": "whatsapp",
    "identifier": "existing_chat"
  },
  "priority": "normal",
  "status": "pending_human_review",
  "recommended_action": "Team member to follow up on WhatsApp regarding laser hair removal and lip blush services",
  "sop_gaps_flagged": 2
}
```

---

## Internal State Log

```json
{
  "session_id": "sess_bloom_20260523_002",
  "conversation_stage": "escalation",
  "messages_total": 6,
  "faq_questions_asked": 2,
  "faq_questions_answered": 0,
  "unanswered_count": 2,
  "escalation_triggered": true,
  "escalation_reason": "unanswered_threshold_exceeded",
  "avg_confidence_score": 0.307,
  "sop_sections_referenced": [
    "services.*",
    "clinic.operating_hours"
  ],
  "sop_gaps_detected": [
    "services.laser_hair_removal",
    "services.lip_blush_tattoo"
  ],
  "qualification_started": false,
  "qualification_complete": false
}
```

---

## Key Observations

| # | Observation | Detail |
|---|-------------|--------|
| 1 | **Honest Uncertainty** | The AI never fabricated information about laser hair removal or lip blush — it clearly stated it didn't have that information rather than guessing. |
| 2 | **Graceful Degradation** | Instead of just saying "I don't know," the AI offered the services it *could* help with, keeping the conversation productive. |
| 3 | **SOP Gap Detection** | Each unanswered query generated a structured gap report, enabling the business to identify which services customers are asking about but aren't documented. |
| 4 | **Threshold-Based Escalation** | Escalation didn't trigger on the first unanswered question — it gave the conversation a chance to pivot. Only after 2 consecutive misses did it escalate, reducing unnecessary handoffs. |
| 5 | **Customer Experience Preserved** | Despite not being able to answer, the AI maintained a helpful, apologetic tone and proactively offered the human handoff — the customer never felt abandoned. |
| 6 | **Demand Signal Capture** | The SOP gaps serve double duty: they route the customer to a human AND provide the business with market intelligence about unmet demand. |
