# genai-service/gemini_client.py

from google import genai
from google.genai import types
import os
import logging

from dotenv import load_dotenv
load_dotenv()

try:
    from .prompt_builder import get_generation_settings
except ImportError:
    from prompt_builder import get_generation_settings

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Config
# -----------------------------
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_OVERRIDE = os.getenv("GEMINI_MODEL")

# -----------------------------
# Initialize Gemini
# -----------------------------
try:
    if not API_KEY:
        raise ValueError("Missing GEMINI_API_KEY")

    client = genai.Client(api_key=API_KEY)

    logging.info("✅ Gemini client initialized")

except Exception as e:
    logging.error(f"❌ Gemini init error: {e}")
    client = None


# -----------------------------
# Generate Response
# -----------------------------
def generate_response(prompt, max_retries=2):
    """
    Generate response with retry + safety
    """

    if client is None:
        logging.error("❌ Gemini client not available")
        return "AI explanation service unavailable."

    settings = get_generation_settings()
    preferred_model = MODEL_OVERRIDE or settings["model"]
    max_output_tokens = settings["max_output_tokens"]

    # Free-tier-safe fallback chain for reliability.
    model_candidates = [preferred_model, "gemini-2.5-flash", "gemini-2.0-flash"]

    for model_name in model_candidates:
        for attempt in range(1, max_retries + 1):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        max_output_tokens=max_output_tokens,
                        temperature=0.2,
                    ),
                )

                if response and response.text:
                    return response.text

                logging.warning(
                    f"⚠️ Empty response for {model_name} (attempt {attempt})"
                )

            except Exception as e:
                logging.error(
                    f"❌ Gemini error for {model_name} (attempt {attempt}): {e}"
                )

            if attempt < max_retries:
                logging.info(f"🔁 Retrying Gemini call for {model_name}...")

    return "Unable to generate explanation at the moment."
