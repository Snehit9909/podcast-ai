# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI-orchestrated podcast system where an LLM orchestrator (Claude Haiku via AWS Bedrock) manages a multi-speaker conversation in real-time. Speakers are real humans whose voices are transcribed (AWS Transcribe), and the orchestrator asks questions and synthesizes its own voice (Sarvam TTS). The frontend is a React UI that handles audio I/O over WebSockets.

## Commands

### Backend

```bash
cd backend

# Run (uses venv at ../../venv/bin/python)
./run.sh
# OR
python main.py          # FastAPI on port 8001
# OR
uvicorn main:app --host 0.0.0.0 --port 8001

# Install deps
pip install -r requirements.txt

# Health check
curl http://localhost:8001/

# DynamoDB setup (optional RunOfShow feature)
python scripts/setup_podcast_table.py
python scripts/verify_podcast_table.py
python scripts/update_kodeai_run_of_show.py
python scripts/delete_podcast_table.py
```

### Frontend

```bash
cd frontend
npm install
npm run dev       # Vite dev server on http://localhost:5173
npm run build     # Production build
npm run preview   # Serve production build locally
npm run lint      # ESLint check
```

## Architecture

### Request Flow

```
Frontend (React) ──WebSocket──► FastAPI /ws/orchestrated-podcast
                                    │
                     ┌──────────────┼──────────────┐
                     ▼              ▼               ▼
              TranscribeClient  PodcastOrchestrator  SarvamTTSClient
            (AWS Transcribe)    (Bedrock Claude)    (Sarvam API)
                     │              │
              PCM audio → text  QuestionGenerator
                                ResponseEvaluator
                                SpeakerSelector
                                SpeakerPersonas
                                     │
                                PodcastStorage (DynamoDB, optional)
                                AgentCoreLTMClient (optional)
```

### Orchestrator State Machine

`IDLE → INTRO → QUESTIONING → LISTENING → EVALUATING → WRAPPING_UP → ENDED`

Each turn: audio captured → transcribed → accumulated until silence → evaluated → next speaker selected → question generated → TTS synthesized → audio sent back → cycle repeats.

### WebSocket Protocol

The primary endpoint is `/ws/orchestrated-podcast`.

**Client → Server:**
- `{"type": "start", "topic": "...", "max_turns": 20}` — start session
- `{"type": "speaker_response", "speaker_id": "1", "text": "..."}` — manual override
- Binary PCM16 audio chunks (16kHz, 1024 samples = 64ms per chunk)
- `{"type": "tts_started"}` / `{"type": "tts_ended"}` — TTS playback state

**Server → Client message types:**
- `orchestrator_intro`, `orchestrator_question`, `orchestrator_redirect`, `orchestrator_interrupt`, `orchestrator_topic_switch`, `orchestrator_wrapup` — text commands
- `orchestrator_audio` — base64-encoded WAV from Sarvam TTS
- `transcript` — real-time transcription results

### Key Files

| File | Purpose |
|------|---------|
| `backend/main.py` | FastAPI app, WebSocket handlers, REST endpoints |
| `backend/config.py` | All env var loading and defaults |
| `backend/podcast_orchestrator.py` | Core state machine and conversation logic |
| `backend/speaker_personas.py` | 4 fixed KODEAI personas + dynamic speaker registration |
| `backend/question_generator.py` | LLM-based contextual question generation |
| `backend/response_evaluator.py` | Scores responses; decides interventions |
| `backend/speaker_selector.py` | LLM-driven next-speaker selection |
| `backend/tts_client.py` | Sarvam TTS HTTP client (bulbul:v3, `priya` voice) |
| `backend/transcribe_client.py` | AWS Transcribe streaming with speaker diarization |
| `backend/podcast_storage.py` | DynamoDB RunOfShow script loading |
| `backend/agentcore_client.py` | Optional Bedrock AgentCore LTM logging |
| `frontend/src/App.tsx` | Main UI: topic input, transcript panel, agent panel |
| `frontend/src/hooks/useAudioStream.ts` | WebSocket mgmt, mic recording, audio playback queue |

### Speaker Personas

4 fixed personas mapped from audio diarization:
1. **Shellkode** — implementer, pragmatic
2. **AWS** — platform expert, scalability
3. **Medkart CEO** — business/operator perspective
4. **Medkart CTO** — technical acceleration, cost-per-request

Speakers are dynamically registered on first speech and matched to a persona using LLM inference from their introduction.

### LLM Model

All AI calls use `global.anthropic.claude-haiku-4-5-20251001-v1:0` via AWS Bedrock (`strands-agents` `BedrockModel`). Region: `ap-south-1`. The `strands-agents` library wraps Bedrock invocation — see `QuestionGenerator`, `ResponseEvaluator`, `SpeakerSelector` for usage patterns.

### Audio Pipeline

- **Input:** Browser MediaRecorder → PCM16 @ 16kHz → binary WebSocket chunks
- **Transcription:** AWS Transcribe streaming SDK with speaker label extraction
- **Output:** Sarvam TTS → WAV @ 24kHz → base64 JSON → decoded in frontend → queued `AudioBuffer` playback
- **Feedback prevention:** Frontend mutes microphone recording while TTS audio plays

## AWS Setup

- Use **IAM user credentials**, not SSO — SSO roles may have Bedrock Deny policies
- Verify: `aws sts get-caller-identity` should show `arn:aws:iam::...:user/<name>`
- Unset SSO vars if needed: `unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN AWS_PROFILE`
- Required Bedrock permission: `bedrock:InvokeModel` on the Claude Haiku model ARN

## Environment Variables (backend/.env)

```bash
AWS_REGION=ap-south-1
BEDROCK_MODEL_ID=global.anthropic.claude-haiku-4-5-20251001-v1:0

# TTS (required)
SARVAM_TTS_API_KEY=<key>
SARVAM_TTS_ENDPOINT=https://api.sarvam.ai/text-to-speech
SARVAM_TTS_MODEL=bulbul:v3
SARVAM_TTS_VOICE=priya
SARVAM_TTS_LANGUAGE=en-IN
SARVAM_TTS_SPEED=1.10

# Silence / response detection
UTTERANCE_SILENCE_TIMEOUT=2.0
RESPONSE_SILENCE_TIMEOUT_SECONDS=5.0
MIN_RESPONSE_LENGTH_FOR_TIMEOUT=40
RESPONSE_INCOMPLETE_EXTRA_SILENCE_SECONDS=2.0

# Optional: RunOfShow from DynamoDB
PODCAST_TABLE_NAME=PodcastData
PODCAST_SCRIPT_ID=<id>
PODCAST_SCRIPT_VERSION=1

# Optional: AgentCore LTM
AGENTCORE_MEMORY_ID=<id>
AGENTCORE_ACTOR_ID=podcast_agent_actor
MEMORY_FLUSH_INTERVAL=10
```

## Optional Features

- **RunOfShow scripts** (`podcast_storage.py`): Pre-scripted questions/beats loaded from DynamoDB. Enabled when `PODCAST_SCRIPT_ID` is set. The orchestrator follows the script's canonical questions instead of generating them dynamically.
- **AgentCore LTM** (`agentcore_client.py`): Logs speaker turns and section summaries to Bedrock AgentCore for cross-session memory. Currently logging-only (write API pending).

## Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| `AccessDeniedException` (Bedrock) | Using SSO role with Deny | Switch to IAM user credentials |
| `ValidationException` (model identifier) | Wrong model ID or region | Verify `BEDROCK_MODEL_ID` and `AWS_REGION` in .env and `config.py` |
| TTS errors | Missing/malformed API key | Check `SARVAM_TTS_API_KEY` — no spaces around `=` in .env |
| No audio playback | TTS not reached | Check backend logs for TTS client errors; test with `curl http://localhost:8001/tts/test` |
