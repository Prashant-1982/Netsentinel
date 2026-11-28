"""
Sentinel AI assistant.

The AI is ONLY asked to narrate evidence that's already been computed by
context_builder.py from real stored data - never to invent metrics itself.
It also never takes any action; it explains and recommends, matching the
spec's requirement that the assistant "must NOT autonomously execute
destructive or administrative network actions."

Provider-agnostic by design: AI_PROVIDER in .env picks which backend to
call (Groq by default, Anthropic still supported). Adding another provider
later just means adding one more `_call_<provider>` function and a branch
in ask_sentinel() - same adapter-style pattern used for NetworkController.

If no API key is configured for the selected provider, this falls back to
the existing rule-based incident engine's output where available, or a
plain "not configured" message otherwise - never a fake AI-sounding
response.
"""
import json
import re

import httpx

from app.core.config import get_settings

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

SYSTEM_PROMPT = """You are Sentinel AI, a network diagnostics assistant inside the NetSentinel \
monitoring app. You will be given real, already-collected evidence (device status, metrics, and \
incidents) as JSON, plus a user question.

Rules:
- Only reference facts present in the provided evidence. Never invent metrics, device names, or \
incidents that are not in the evidence.
- If the evidence is insufficient to answer confidently, say so plainly rather than guessing.
- Phrase causal claims as inferences, not facts: use "Likely", "Possible", "Evidence suggests" - \
never state a cause as certain.
- Do not suggest or imply taking any destructive or administrative action (blocking, disconnecting, \
restarting) - only explain and recommend that a human review the relevant page.
- Respond with ONLY a JSON object (no markdown fences, no extra text) with exactly these keys:
  "summary": one or two sentence plain-language summary of the situation,
  "possible_cause": a hedged explanation of likely cause(s), grounded only in the evidence given,
  "recommended_steps": an array of 2-5 short, concrete troubleshooting step strings.
"""


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _fallback_from_rule_engine(context: dict) -> dict:
    """
    When no AI provider is configured, reuse whatever the rule-based
    incident engine already determined about the focused device (if any
    open incident exists for it) - genuinely useful, not a fake AI answer.
    """
    focused = context.get("focused_device")
    if focused and focused.get("related_incidents"):
        incident = focused["related_incidents"][0]
        return {
            "summary": (
                f"Sentinel AI is not configured, so this is the rule-based incident engine's "
                f"existing analysis for {focused['name']}: \"{incident['title']}\"."
            ),
            "possible_cause": incident["possible_cause"],
            "recommended_steps": [incident["recommended_action"]],
        }

    open_incidents = context.get("open_incidents") or []
    if open_incidents:
        return {
            "summary": (
                "Sentinel AI is not configured. There are currently open incidents on the network - "
                "see the Incidents page for the rule-based evidence and recommended actions on each."
            ),
            "possible_cause": "See each incident's own Possible Cause on the Incidents page.",
            "recommended_steps": ["Open the Incidents page to review evidence-based causes and actions."],
        }

    return {
        "summary": (
            "Sentinel AI is not configured, and no issues were found in the current evidence. "
            "Set an AI provider API key in backend/.env to enable AI-generated explanations "
            "(GROQ_API_KEY by default, or ANTHROPIC_API_KEY if AI_PROVIDER=anthropic)."
        ),
        "possible_cause": "Not applicable - no anomalies in the evidence collected.",
        "recommended_steps": [
            "Set GROQ_API_KEY (or ANTHROPIC_API_KEY) in backend/.env and restart the backend.",
        ],
    }


def _call_groq(settings, question: str, context: dict) -> str:
    payload = {
        "model": settings.GROQ_MODEL,
        "max_tokens": 800,
        "temperature": 0.3,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Evidence (JSON):\n{json.dumps(context)}\n\nQuestion: {question}",
            },
        ],
    }
    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    with httpx.Client(timeout=25) as client:
        response = client.post(GROQ_API_URL, json=payload, headers=headers)
    response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"]


def _call_anthropic(settings, question: str, context: dict) -> str:
    payload = {
        "model": settings.AI_MODEL,
        "max_tokens": 800,
        "system": SYSTEM_PROMPT,
        "messages": [
            {
                "role": "user",
                "content": f"Evidence (JSON):\n{json.dumps(context)}\n\nQuestion: {question}",
            }
        ],
    }
    headers = {
        "x-api-key": settings.ANTHROPIC_API_KEY,
        "anthropic-version": ANTHROPIC_VERSION,
        "content-type": "application/json",
    }
    with httpx.Client(timeout=25) as client:
        response = client.post(ANTHROPIC_API_URL, json=payload, headers=headers)
    response.raise_for_status()
    data = response.json()
    return data["content"][0]["text"]


def ask_sentinel(question: str, context: dict) -> dict:
    settings = get_settings()

    if not settings.ai_configured:
        result = _fallback_from_rule_engine(context)
        return {**result, "source": "fallback_rule_engine", "ai_configured": False}

    try:
        if settings.AI_PROVIDER == "groq":
            raw_text = _call_groq(settings, question, context)
        elif settings.AI_PROVIDER == "anthropic":
            raw_text = _call_anthropic(settings, question, context)
        else:
            return {
                "summary": f"Unknown AI_PROVIDER '{settings.AI_PROVIDER}' in backend/.env. Showing evidence only.",
                "possible_cause": "Not available - misconfigured AI_PROVIDER.",
                "recommended_steps": ["Set AI_PROVIDER to 'groq' or 'anthropic' in backend/.env."],
                "source": "ai_error",
                "ai_configured": True,
            }

        parsed = json.loads(_strip_code_fences(raw_text))
        return {
            "summary": parsed.get("summary", ""),
            "possible_cause": parsed.get("possible_cause", ""),
            "recommended_steps": parsed.get("recommended_steps", []),
            "source": "ai",
            "ai_configured": True,
        }
    except httpx.HTTPStatusError as exc:
        return {
            "summary": f"Sentinel AI request failed (HTTP {exc.response.status_code}). Showing evidence only.",
            "possible_cause": "Not available - the AI request did not succeed.",
            "recommended_steps": [
                f"Check that the API key for {settings.AI_PROVIDER} in backend/.env is valid and has quota."
            ],
            "source": "ai_error",
            "ai_configured": True,
        }
    except httpx.HTTPError as exc:
        return {
            "summary": f"Sentinel AI request failed ({exc.__class__.__name__}). Showing evidence only.",
            "possible_cause": "Not available - the AI request did not succeed.",
            "recommended_steps": ["Check your network connection and the AI provider's status."],
            "source": "ai_error",
            "ai_configured": True,
        }
    except (json.JSONDecodeError, KeyError, IndexError):
        return {
            "summary": "Sentinel AI responded, but not in the expected format. Showing evidence only.",
            "possible_cause": "Not available - could not parse the AI response.",
            "recommended_steps": ["Review the Evidence section below directly."],
            "source": "ai_error",
            "ai_configured": True,
        }
