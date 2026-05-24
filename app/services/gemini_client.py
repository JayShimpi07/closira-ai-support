"""
gemini_client.py — Centralised client for the Google Gemini API.

Provides initializing logic and helper functions to call Gemini 2.0 Flash
with retry logic, message conversion, and robust fallback.
"""

from __future__ import annotations

from typing import Any, Optional
import google.generativeai as genai  # pyrefly: ignore[missing-import]
from tenacity import retry, stop_after_attempt, wait_exponential  # pyrefly: ignore[missing-import]

from app.config import gemini_config
from app.logger import get_logger

logger = get_logger("gemini_client")

# Thread-safe initialization flag
_initialized = False


def init_gemini() -> None:
    """Initialize the Google Generative AI SDK with the configured API key."""
    global _initialized
    if not _initialized:
        gemini_config.validate()
        api_key = gemini_config.api_key
        genai.configure(api_key=api_key)
        _initialized = True
        logger.info("Google Gemini SDK initialized successfully.")


def format_messages_for_gemini(
    messages: list[dict[str, str]]
) -> tuple[Optional[str], list[dict[str, Any]]]:
    """Convert OpenAI message list to Gemini system instruction and content list.

    Extracts system prompt and merges consecutive user or assistant/model messages
    to prevent Gemini API validation errors.

    Args:
        messages: List of OpenAI-style messages dicts (role, content).

    Returns:
        A tuple of (system_instruction_str or None, formatted_contents_list).
    """
    system_instruction: Optional[str] = None
    contents: list[dict[str, Any]] = []

    for msg in messages:
        role = msg.get("role")
        content = msg.get("content", "")
        if not content:
            continue

        if role == "system":
            if system_instruction is None:
                system_instruction = content
            else:
                system_instruction += "\n" + content
        else:
            # Map roles: 'assistant' -> 'model', 'user' -> 'user'
            gemini_role = "user" if role == "user" else "model"
            
            # Merge consecutive messages with same role
            if contents and contents[-1]["role"] == gemini_role:
                contents[-1]["parts"][0] += "\n" + content
            else:
                contents.append({"role": gemini_role, "parts": [content]})

    # Ensure contents starts with "user" role to prevent Gemini API validation errors
    if contents and contents[0]["role"] == "model":
        contents.insert(0, {"role": "user", "parts": ["Hello"]})

    return system_instruction, contents


def get_rule_based_fallback(user_message: str) -> str:
    """Provide rule-based SOP responses when Gemini API fails.

    This ensures the support assistant never crashes and maintains 
    reliability using grounding information from the SOP.

    Args:
        user_message: The user's query string.

    Returns:
        A grounded fallback response.
    """
    msg = user_message.lower()

    # Check services first
    if "botox" in msg:
        return (
            "Botox treatments start from £200. Botox is an anti-wrinkle injection to "
            "smooth fine lines and wrinkles, taking 30 minutes. Aftercare: Avoid touching "
            "the treated area for 4 hours, and no strenuous exercise for 24 hours."
        )
    if "dermal filler" in msg or "filler" in msg:
        return (
            "Dermal Fillers start from £250. They restore volume and enhance facial contours, "
            "taking 45 minutes. Aftercare: Mild swelling is normal. Avoid extreme heat for 48 hours."
        )
    if "peel" in msg or "chemical peel" in msg:
        return (
            "Chemical Peels start from £120. They are medical-grade peels to improve skin "
            "texture, tone, and radiance, taking 30 minutes. Aftercare: Apply SPF 50 daily for "
            "at least two weeks post-treatment."
        )
    if "microneedling" in msg or "needle" in msg:
        return (
            "Microneedling treatments start from £180. They rejuvenate the skin using collagen "
            "stimulation, taking 60 minutes. Aftercare: Avoid makeup for 24 hours, and keep skin hydrated."
        )
    if "consultation" in msg:
        return (
            "We offer complimentary 20-minute consultations to discuss your goals and "
            "create a personalised treatment plan. They are completely free with no obligation."
        )

    # Check FAQ
    if "park" in msg or "car" in msg or "parking" in msg:
        return "Yes, there is a pay-and-display car park directly behind our clinic on Bloom Lane."
    if "payment" in msg or "pay" in msg or "interest" in msg or "finance" in msg:
        return (
            "We accept Cash, Card, and Bank Transfer. We also offer interest-free payment "
            "plans for treatments over £300. Please ask during your consultation."
        )
    if "age" in msg or "old" in msg or "18" in msg:
        return "All clients must be 18 years or older for aesthetic treatments."
    if "hour" in msg or "open" in msg or "when" in msg or "time" in msg:
        return "Bloom Aesthetics Clinic is open Mon–Sat, 9 am–7 pm."
    if "location" in msg or "where" in msg or "address" in msg:
        return "We are located at 123 Bloom Street, London, W1K 3AB."
    if "cancel" in msg or "policy" in msg:
        return "We require at least 24 hours' notice for cancellations. Late cancellations or no-shows may be charged a £50 fee."
    if "booking" in msg or "book" in msg or "appointment" in msg:
        return (
            "You can book via WhatsApp at +44 7700 900123, through our website at "
            "bloomaesthetics.co.uk, or call us on +44 20 7946 0958."
        )

    return (
        "I'm sorry, I'm having trouble connecting right now. Please contact us directly "
        "at +44 20 7946 0958 or hello@bloomaesthetics.co.uk so our team can assist you."
    )


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True,
)
def _call_gemini_api_with_retry(
    contents: list[dict[str, Any]],
    system_instruction: Optional[str] = None,
    temperature: float = 0.2,
    max_tokens: int = 1024,
) -> str:
    """Execute raw Gemini API call with retries.

    Args:
        contents: Formatted Gemini chat/contents history.
        system_instruction: Instruction passed as system instructions.
        temperature: Temperature setting.
        max_tokens: Max output tokens.

    Returns:
        LLM response text.
    """
    init_gemini()
    model = genai.GenerativeModel(
        model_name=gemini_config.model,
        system_instruction=system_instruction,
    )
    generation_config = genai.types.GenerationConfig(
        temperature=temperature,
        max_output_tokens=max_tokens,
    )
    response = model.generate_content(
        contents,
        generation_config=generation_config,
    )
    return response.text


def generate_response(
    messages: list[dict[str, str]],
    temperature: float = 0.2,
    max_tokens: int = 1024,
) -> str:
    """Initialize Gemini safely, format messages, handle retries, exceptions and fallback.

    Args:
        messages: List of conversation messages (role, content).
        temperature: Temperature setting for generation.
        max_tokens: Max output tokens.

    Returns:
        The generated response string (either from API or fallback).
    """
    try:
        system_instruction, contents = format_messages_for_gemini(messages)
        return _call_gemini_api_with_retry(
            contents=contents,
            system_instruction=system_instruction,
            temperature=temperature,
            max_tokens=max_tokens,
        )
    except Exception as exc:
        logger.error("Gemini API call failed: %s. Using rule-based fallback.", exc)
        
        # 1. Extract the actual user query (skip format instructions if present)
        user_message = ""
        for msg in reversed(messages):
            content = msg.get("content", "")
            if msg.get("role") == "user" and "JSON object" not in content and "json" not in content.lower():
                user_message = content
                break
                
        # 2. Get the plain rule-based response
        fallback_text = get_rule_based_fallback(user_message)
        
        # 3. Detect if FAQ agent is calling (expects confidence JSON)
        is_faq = False
        for msg in messages:
            content_str = msg.get("content", "")
            if "confidence" in content_str and "source_field" in content_str:
                is_faq = True
                break
                
        if is_faq:
            # Check if we were able to answer the question
            is_answerable = "I'm sorry, I'm having trouble" not in fallback_text
            confidence = 1.0 if is_answerable else 0.0
            source_field = "services" if ("Botox" in fallback_text or "Fillers" in fallback_text or "Chemical" in fallback_text or "Microneedling" in fallback_text) else "general"
            if not is_answerable:
                source_field_val = "null"
            else:
                source_field_val = f'"{source_field}"'
            # Append JSON block
            fallback_text += f'\n{{"confidence": {confidence}, "source_field": {source_field_val}, "is_answerable": {str(is_answerable).lower()}}}'
            
        # 4. Detect if Qualification agent is calling (expects qualification JSON)
        is_qualification = False
        for msg in messages:
            if msg.get("role") == "system":
                system_prompt = msg.get("content", "")
                if "LEAD QUALIFICATION" in system_prompt:
                    is_qualification = True
                    break
                    
        if is_qualification:
            # Simple keyword matching to extract info
            treatment_interest = "null"
            is_returning_client = "null"
            msg_lower = user_message.lower()
            if "botox" in msg_lower:
                treatment_interest = '"Botox"'
            elif "filler" in msg_lower:
                treatment_interest = '"Dermal Fillers"'
            elif "peel" in msg_lower:
                treatment_interest = '"Chemical Peels"'
            elif "needle" in msg_lower:
                treatment_interest = '"Microneedling"'
                
            if "yes" in msg_lower or "returning" in msg_lower:
                is_returning_client = "true"
            elif "no" in msg_lower or "first" in msg_lower:
                is_returning_client = "false"
                
            # Append qualification json block
            fallback_text += f'\n```json\n{{\n  "treatment_interest": {treatment_interest},\n  "is_returning_client": {is_returning_client},\n  "preferred_date": null,\n  "qualification_complete": false\n}}\n```'
            
        # 5. Detect if Escalation agent is calling (expects escalation JSON)
        is_escalation = False
        for msg in messages:
            if msg.get("role") == "system" and "escalation detection" in msg.get("content", "").lower():
                is_escalation = True
                break
                
        if is_escalation:
            # Determine if we should escalate via keyword matching
            should_escalate_flag = "false"
            reason = "null"
            msg_lower = user_message.lower()
            if any(k in msg_lower for k in ["complaint", "unhappy", "disappointed", "dissatisfied"]):
                should_escalate_flag = "true"
                reason = '"complaint"'
            elif any(k in msg_lower for k in ["side effect", "allergic", "allergy", "pregnant", "medication", "medical"]):
                should_escalate_flag = "true"
                reason = '"medical_question"'
            elif any(k in msg_lower for k in ["discount", "cheaper", "negotiate", "price match", "too expensive"]):
                should_escalate_flag = "true"
                reason = '"pricing_negotiation"'
            elif any(k in msg_lower for k in ["speak to someone", "talk to a human", "real person", "manager"]):
                should_escalate_flag = "true"
                reason = '"explicit_human_request"'
            elif any(k in msg_lower for k in ["swelling", "infection", "emergency", "reaction"]):
                should_escalate_flag = "true"
                reason = '"safety_concern"'
                
            fallback_text = f'{{\n  "escalate": {should_escalate_flag},\n  "reason": {reason},\n  "confidence": 1.0,\n  "details": "Fallback scan determined escalation"\n}}'
            
        return fallback_text
