# Demo checklist – run through before the demo

## 1. AWS credentials (Bedrock)

- [ ] **Use IAM user credentials** (not SSO) so Bedrock isn’t blocked by a Deny.
  - In the terminal where you’ll run the backend:
    - `unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN AWS_PROFILE` (if you had SSO exported).
    - Then either rely on default profile or `export AWS_PROFILE=sagar-iam` (or whatever profile uses your IAM user).
- [ ] **Verify identity:**  
  `aws sts get-caller-identity`  
  You should see `arn:aws:iam::...:user/sagar` (or your IAM user), not `assumed-role/.../AWSReservedSSO_...`.

## 2. Backend (`aws_transcribe/backend`)

- [ ] **Activate venv** (if you use one):  
  `source /path/to/venv/bin/activate` (e.g. from repo root: `source venv/bin/activate`).
- [ ] **Install deps:**  
  `pip install -r requirements.txt`
- [ ] **.env in place** and correct:
  - `AWS_REGION=ap-south-1`
  - `BEDROCK_MODEL_ID=global.anthropic.claude-haiku-4-5-20251001-v1:0` (or leave unset; config will set it for ap-south-1)
  - `SARVAM_TTS_API_KEY` and `SARVAM_TTS_ENDPOINT` set (required for TTS)
  - `AGENTCORE_MEMORY_ID` set if you use LTM logging
- [ ] **Start backend:**  
  From `aws_transcribe/backend`:  
  `python main.py`  
  (or `uvicorn main:app --host 0.0.0.0 --port 8001`)  
  You should see “Server starting…” and no import errors.
- [ ] **Quick health check:**  
  `curl http://localhost:8001/`  
  Should return something like `{"status":"running","agent":"Cupcake"}`.

## 3. Frontend (if you demo the UI)

- [ ] **Backend must be running** on port **8001** (or the port your frontend expects).
- [ ] Frontend is configured to use `ws://localhost:8001/ws/orchestrated-podcast` (see `aws_transcribe/frontend/src/hooks/useAudioStream.ts` for local dev).
- [ ] Install and run frontend (e.g. `npm install && npm run dev` from `aws_transcribe/frontend`).

## 4. One full flow test (before demo day)

- [ ] Start backend → start frontend → open app → start an orchestrated podcast with a topic.
- [ ] Confirm you see: Bedrock model log line, TTS audio (if Sarvam is configured), no AccessDeniedException or “model identifier is invalid”.

## 5. Optional / nice-to-have

- [ ] DynamoDB RunOfShow: if you use a script, ensure the table exists in the same region and `PODCAST_SCRIPT_ID` / `PODCAST_SCRIPT_VERSION` in .env match.
- [ ] AgentCore LTM: if you use it, ensure `AGENTCORE_MEMORY_ID` is set and the memory exists in the same account/region.

---

**If something fails**

- **AccessDeniedException (Bedrock):** You’re still using SSO or a role with a Deny. Use IAM user credentials and unset SSO env vars.
- **ValidationException (model identifier):** Backend should use `global.anthropic.claude-haiku-4-5-20251001-v1:0` in ap-south-1; check `config.py` and .env.
- **TTS errors:** Check `SARVAM_TTS_API_KEY` and `SARVAM_TTS_ENDPOINT`; ensure no spaces around `=` in .env for those vars.
