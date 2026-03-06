# How Run of Show (ROS) works from DynamoDB

## 1. Where it’s stored

- **Table:** `PODCAST_TABLE_NAME` (env) or `PodcastData`
- **Region:** `AWS_REGION` (e.g. `ap-south-1`)
- **Key:**
  - `pk` = `SCRIPT#{script_id}`   (e.g. `SCRIPT#aws-serverless-best-practices`)
  - `sk`  = `VERSION#{version}`   (e.g. `VERSION#1`)

So one “script” is one item. Different `script_id` or `version` = different item.

## 2. How it’s loaded

- **When:** On **start** of an orchestrated podcast (WebSocket message `type: "start"`).
- **From:** `main.py` calls `get_run_of_show(script_id, script_version)`.
- **IDs:**  
  - `script_id` = `message.get("script_id")` or env `PODCAST_SCRIPT_ID` (default `aws-serverless-best-practices`)  
  - `script_version` = `message.get("script_version")` or env `PODCAST_SCRIPT_VERSION` (default `1`)
- **Code:** `podcast_storage.get_run_of_show()` does a DynamoDB **GetItem** with that `pk`/`sk`, deserializes the item to a Python dict, and returns it (or `None` if missing).

So “ROS from DB” = one GetItem per podcast start, then the rest of the flow uses that in-memory dict.

## 3. Shape of the document (in DB / in memory)

ROS is a single JSON-like object. Minimal shape:

```text
{
  "pk": "SCRIPT#aws-serverless-best-practices",
  "sk": "VERSION#1",
  "type": "SCRIPT",
  "title": "...",
  "topic": "...",
  "version": 1,
  "sections": [
    {
      "id": "intro",
      "title": "Introductions and Topic Setup",
      "goals": [ "..." ],
      "beats": [
        {
          "id": "intro.host-welcome",
          "objective": "Host welcomes audience and frames the topic",
          "target_role_or_speaker": "All",
          "mustAsk": [
            "Welcome everyone to our podcast on ... Can you all briefly introduce yourselves?"
          ],
          "optionalAsk": [ "..." ],
          "allowedTangents": [ "..." ],
          "exitCriteria": "..."
        }
      ]
    }
  ]
}
```

- **sections:** Ordered list of segments (e.g. intro → customer context → architecture → wrapup).
- **beats:** Ordered list of steps inside a section. Each beat can drive:
  - **Who speaks:** `target_role_or_speaker` (e.g. `"Customer"`, `"AWS Expert"`, `"All"`).
  - **What’s asked:** `mustAsk` (and optionally `optionalAsk`).

So “ROS from DB” means: this whole structure is loaded once from DynamoDB and then used as the script for the rest of the session.

## 4. How the orchestrator uses it

- **Initialization:** If `get_run_of_show` returns something with `sections`, the orchestrator sets:
  - `current_section_id` = first section’s `id`
  - `current_beat_id` = first beat’s `id` in that section
- **State:** It keeps `current_section_id`, `current_beat_id`, and `asked_question_ids` (e.g. `intro.host-welcome.q1`) in memory for the lifetime of that podcast run.

### Picking the next question (scripted vs dynamic)

1. **Current beat:** `_get_current_beat()` finds the beat in `run_of_show["sections"]` that matches `current_section_id` and `current_beat_id`.
2. **Scripted question:** If that beat has `mustAsk`:
   - It looks for the first question in `mustAsk` whose canonical id (`{beat_id}.q1`, `.q2`, …) is **not** in `asked_question_ids`.
   - If it finds one, it uses that text as the question (optionally prefixed with the speaker name) and appends the id to `asked_question_ids`.
3. **Exhausted mustAsk:** If for the current beat all `mustAsk` questions are already asked:
   - It calls `_advance_beat()` to move to the next beat (or next section’s first beat).
   - Then it re-runs the same “pick next scripted question” logic for the new beat. If it finds a question, it uses it; otherwise it keeps advancing until there’s a beat with an unasked `mustAsk` or no more beats.
4. **No scripted question:** If there is no ROS, or no current beat, or no unasked `mustAsk` left (and no beat left after advancing), the orchestrator uses **dynamic** mode: it calls `question_generator.generate_question(...)` (LLM) to generate the next question.

So “ROS from DB” drives **which** questions are asked and in what order when scripted; when the script runs out or isn’t present, it falls back to the LLM.

### Picking the next speaker (scripted hint vs LLM)

- **Current beat** again from `_get_current_beat()`.
- If the beat has `target_role_or_speaker` and it’s not `"All"`:
  - The orchestrator first tries to pick a speaker by **name** or **role** matching that string (from active participants).
  - If it finds one, that speaker is chosen; no LLM for this step.
- Otherwise it falls back to **SpeakerSelector** (LLM) to choose the next speaker.

So ROS from DB can also steer **who** gets the next question, per beat.

### Advancing sections/beats

- **`_advance_beat()`** moves:
  - Either to the **next beat** in the same section, or
  - If this was the last beat of the section, to the **first beat of the next section**.
- It only updates in-memory state (`current_section_id`, `current_beat_id`). It does **not** read from DynamoDB again; everything after load is from the one ROS dict.
- When the user says “start” / “let’s go” after intros, the code can call `_advance_beat()` once so the first content question comes from the first content beat (e.g. skip re-asking the intro welcome).

## 5. End-to-end flow (with ROS from DB)

1. Client sends `{ "type": "start", "topic": "...", "script_id": "...", "script_version": 1 }`.
2. Backend calls `get_run_of_show(script_id, script_version)` → **one DynamoDB GetItem**.
3. If an item exists, it’s deserialized and passed as `run_of_show` into `PodcastOrchestrator(...)`.
4. Orchestrator initializes `current_section_id` / `current_beat_id` from the first section/beat.
5. For each turn it:
   - Resolves the current beat from the in-memory `run_of_show`.
   - Picks next speaker (using `target_role_or_speaker` if set, else LLM).
   - Picks next question (next unasked `mustAsk` for current beat; if exhausted, advance beat/section and repeat; else LLM).
6. When a question is asked, its canonical id is stored in `asked_question_ids` so it isn’t repeated.
7. No further reads from DynamoDB for that podcast session; all ROS behavior is from the single document loaded at start.

## 6. Putting a ROS in the DB (demo script)

- **Script:** `aws_transcribe/backend/scripts/setup_podcast_table.py`
- It creates the table (if needed) and inserts one demo ROS via `put_item` (same `pk`/`sk` pattern).
- The demo ROS is built by `get_demo_run_of_show()` in that script (sections, beats, `mustAsk`, `target_role_or_speaker`, etc.).

So “ROS from DB” = one document per (script_id, version) stored with that key pattern, loaded once at podcast start, then used in memory for the whole run.
