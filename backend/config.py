"""
Configuration file for AWS Transcribe + Sarvam TTS system
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from this file's directory (backend/) so it works regardless of cwd
_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(_env_path)

# ─── AWS Configuration ───────────────────────────────────────────────────────
AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
_raw_model_id = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-haiku-4-5-20251001-v1:0")
# Claude Haiku 4.5 in ap-south-1 requires the GLOBAL inference profile (AWS inference-profiles-support).
# Use global.anthropic.claude-haiku-4-5-20251001-v1:0 — apac./us./eu. are invalid for this model.
if not any(_raw_model_id.startswith(p) for p in ("global.", "apac.", "us.", "eu.")):
    _region = os.getenv("AWS_REGION", "ap-south-1")
    if _region.startswith("ap-"):
        _raw_model_id = "global." + _raw_model_id  # Global profile supports ap-south-1
    elif _region.startswith("us-") or _region.startswith("ca-"):
        _raw_model_id = "us." + _raw_model_id
    elif _region.startswith("eu-") or _region.startswith("me-") or _region.startswith("il-"):
        _raw_model_id = "eu." + _raw_model_id
BEDROCK_MODEL_ID = _raw_model_id

# ─── Agent Configuration ─────────────────────────────────────────────────────
AGENT_TRIGGER_NAME = os.getenv("AGENT_TRIGGER_NAME", "Cupcake")
MAX_BUFFER_SIZE = int(os.getenv("MAX_BUFFER_SIZE", "100"))
UTTERANCE_SILENCE_TIMEOUT = float(os.getenv("UTTERANCE_SILENCE_TIMEOUT", "2.0"))

# Response completion (orchestrated podcast: when to treat speaker as "done")
RESPONSE_SILENCE_TIMEOUT_SECONDS = float(os.getenv("RESPONSE_SILENCE_TIMEOUT_SECONDS", "5.0"))
MIN_RESPONSE_LENGTH_FOR_TIMEOUT = int(os.getenv("MIN_RESPONSE_LENGTH_FOR_TIMEOUT", "40"))
RESPONSE_INCOMPLETE_EXTRA_SILENCE_SECONDS = float(os.getenv("RESPONSE_INCOMPLETE_EXTRA_SILENCE_SECONDS", "2.0"))

# ─── Sarvam TTS Configuration ────────────────────────────────────────────────
SARVAM_TTS_API_KEY = os.getenv("SARVAM_TTS_API_KEY", "YOUR_SARVAM_API_KEY_HERE")
SARVAM_TTS_ENDPOINT = os.getenv("SARVAM_TTS_ENDPOINT", "https://api.sarvam.ai/text-to-speech")

# TTS Model Configuration (bulbul:v3 = latest, 30+ voices; bulbul:v2 = legacy, pitch/loudness)
SARVAM_TTS_MODEL = os.getenv("SARVAM_TTS_MODEL", "bulbul:v3")

# TTS Voice Configuration (Priya is v3 female voice; v2 uses anushka, vidya, abhilash, etc.)
SARVAM_TTS_VOICE = os.getenv("SARVAM_TTS_VOICE", "priya")
SARVAM_TTS_LANGUAGE = os.getenv("SARVAM_TTS_LANGUAGE", "en-IN")  # en-IN for Indian English
SARVAM_TTS_SPEED = float(os.getenv("SARVAM_TTS_SPEED", "1.10"))  # Pace: v3 0.5–2.0, v2 0.3–3.0
SARVAM_TTS_PITCH = float(os.getenv("SARVAM_TTS_PITCH", "0"))  # v2 only (-0.75 to 0.75)
SARVAM_TTS_SAMPLE_RATE = int(os.getenv("SARVAM_TTS_SAMPLE_RATE", "24000"))  # v3 default 24000
SARVAM_TTS_LOUDNESS = float(os.getenv("SARVAM_TTS_LOUDNESS", "1.5"))  # v2 only (0.3–3.0)
SARVAM_TTS_TEMPERATURE = float(os.getenv("SARVAM_TTS_TEMPERATURE", "0.6"))  # v3 only (0.01–2.0)

# Audio format configuration
SARVAM_TTS_AUDIO_FORMAT = os.getenv("SARVAM_TTS_AUDIO_FORMAT", "wav")  # wav, mp3, or pcm

# TTS Text Preprocessing
SARVAM_TTS_PREPROCESS_TEXT = os.getenv("SARVAM_TTS_PREPROCESS_TEXT", "true").lower() == "true"

# ─── STT Configuration ───────────────────────────────────────────────────────
STT_ENDPOINT = os.getenv("STT_ENDPOINT", "")  # Placeholder for custom STT endpoint if needed

# ─── Memory Configuration ────────────────────────────────────────────────────
AGENTCORE_MEMORY_ID = os.getenv("AGENTCORE_MEMORY_ID", "")
AGENTCORE_ACTOR_ID = "podcast_agent_actor"
RECENT_CONTEXT_WINDOW = int(os.getenv("RECENT_CONTEXT_WINDOW", "20"))
MEMORY_FLUSH_INTERVAL = int(os.getenv("MEMORY_FLUSH_INTERVAL", "10"))

# STM (Short-Term Memory) Configuration
STM_MAX_MESSAGES = int(os.getenv("STM_MAX_MESSAGES", "50"))
STM_TIME_WINDOW_MINUTES = int(os.getenv("STM_TIME_WINDOW_MINUTES", "30"))

# LTM (Long-Term Memory) Configuration
LTM_FLUSH_THRESHOLD = int(os.getenv("LTM_FLUSH_THRESHOLD", "15"))
LTM_SUMMARY_ENABLED = os.getenv("LTM_SUMMARY_ENABLED", "true").lower() == "true"
