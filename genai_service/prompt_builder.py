# genai-service/prompt_builder.py

from typing import Any, Dict

# Stable free model for Gemini API text generation (as of 2026-04).
GEMINI_MODEL = "gemini-2.5-flash-lite"

# Model-level limits from Gemini model docs.
MODEL_INPUT_TOKEN_LIMIT = 1_048_576
MODEL_OUTPUT_TOKEN_LIMIT = 65_536

# App-level response cap for concise fraud explanations.
APP_MAX_OUTPUT_TOKENS = 700

# Prompt-size guardrails (to avoid very large prompts from noisy payloads).
MAX_FEATURE_ITEMS = 40
MAX_VALUE_CHARS = 240

def _truncate(value: Any, max_chars: int = MAX_VALUE_CHARS) -> str:
    text = str(value)
    if len(text) <= max_chars:
        return text
    return f"{text[:max_chars]}... [truncated]"


def format_dict(data: Dict[str, Any], indent: int = 2, max_items: int = MAX_FEATURE_ITEMS):
    """
    Format dictionary into readable key-value lines
    """
    if not data:
        return "None"

    lines = []
    items = list(data.items())
    for k, v in items[:max_items]:
        lines.append(f"{' ' * indent}- {k}: {_truncate(v)}")

    remaining = len(items) - max_items
    if remaining > 0:
        lines.append(f"{' ' * indent}- ... and {remaining} more fields omitted")
    return "\n".join(lines)


def build_prompt(txn):
    """
    Build structured prompt for fraud explanation
    """

    try:
        features = txn.get("features", {})
        graph = txn.get("graph_features", {})
        preds = txn.get("predictions", {})

        sender = txn.get("sender") or txn.get("sender_vpa") or "unknown"
        receiver = txn.get("receiver") or txn.get("receiver_vpa") or "unknown"
        amount = txn.get("amount", 0)
        timestamp = txn.get("timestamp", "unknown")
        risk_tier = str(txn.get("risk_tier", "unknown")).replace("_", " ")
        score = txn.get("ensemble_score", txn.get("score", 0))

        fraud_prob = preds.get("fraud_prob", score)
        iso_score = preds.get("iso_score", 0)
        recon_error = preds.get("recon_error", 0)

        prompt = f"""
You are an expert fraud detection analyst AI.

Analyze the following UPI transaction and generate a structured fraud report.

======================
TRANSACTION DETAILS
======================
- Sender: {sender}
- Receiver: {receiver}
- Amount: {amount}
- Timestamp: {timestamp}
- Risk Tier: {risk_tier}
- Ensemble Score: {score}

======================
MODEL SCORES
======================
- Fraud Probability: {fraud_prob}
- Isolation Score: {iso_score}
- Reconstruction Error: {recon_error}

======================
FEATURES
======================
{format_dict(features)}

======================
GRAPH CONTEXT
======================
{format_dict(graph)}

======================
INSTRUCTIONS
======================
Generate EXACTLY 5 sections:

1. Fraud Summary (2–3 lines)
2. Model Breakdown (explain each score)
3. Transaction Pattern (behavior insights)
4. Network Context (graph analysis)
5. Recommended Actions (clear steps)

Rules:
- Be concise and professional
- Avoid repetition
- Use bullet points where useful
- Do NOT add extra sections
- Keep total response under 450 words
"""

        return prompt.strip()

    except Exception:
        return "Explain this transaction risk."


def get_generation_settings() -> Dict[str, Any]:
    """
    Shared model settings used by Gemini client.
    """
    return {
        "model": GEMINI_MODEL,
        "max_output_tokens": APP_MAX_OUTPUT_TOKENS,
        "model_output_token_limit": MODEL_OUTPUT_TOKEN_LIMIT,
        "model_input_token_limit": MODEL_INPUT_TOKEN_LIMIT,
    }
