"""
Podcast Orchestrator - Central controller for AI-moderated podcast with 5 speakers
"""
import asyncio
import logging
from typing import Dict, List, Optional, Callable, Awaitable
from datetime import datetime
from enum import Enum

from strands.models import BedrockModel
from strands import Agent

from speaker_personas import (
    get_persona,
    get_speaker_name,
    set_speaker_name,
    get_all_participants,
    add_participant,
    detect_role_from_introduction,
    increment_turn_count,
    reset_participants,
    role_matches_target,
)
from response_evaluator import ResponseEvaluator
from question_generator import QuestionGenerator
from speaker_selector import SpeakerSelector

logger = logging.getLogger("orchestrator")

# Optional LTM client for logging turns/section summaries (type hint only)
try:
    from agentcore_client import AgentCoreLTMClient
except ImportError:
    AgentCoreLTMClient = None

class PodcastState(Enum):
    """Current state of the podcast"""
    IDLE = "idle"
    INTRO = "intro"
    QUESTIONING = "questioning"
    LISTENING = "listening"
    INTRO_WAITING = "intro_waiting"
    EVALUATING = "evaluating"
    INTERRUPTING = "interrupting"
    WRAPPING_UP = "wrapping_up"
    ENDED = "ended"

class PodcastOrchestrator:
    """
    Central orchestrator that controls the podcast flow:
    - Generates questions based on topic and speaker persona
    - Listens to speaker responses
    - Evaluates responses for relevance
    - Interrupts politely when needed
    - Maintains conversation context
    """

    def __init__(
        self,
        model: BedrockModel,
        topic: str,
        max_turns: int = 25,
        min_turns_per_speaker: int = 2,
        run_of_show: Optional[Dict] = None,
        session_id: Optional[str] = None,
        ltm_client: Optional["AgentCoreLTMClient"] = None,
        start_from_section: Optional[str] = None,
    ):
        self.model = model
        self.topic = topic
        self.max_turns = max_turns
        self.min_turns_per_speaker = min_turns_per_speaker

        # Optional script (RunOfShow) and session metadata
        self.run_of_show = run_of_show or {}
        self.session_id = session_id
        self.ltm_client = ltm_client

        # Script state (only used when run_of_show is provided)
        self.current_section_id: Optional[str] = None
        self.current_beat_id: Optional[str] = None
        # Track which canonical questions have been asked per beat
        # Stored as canonical ids like \"beat_id.q1\"
        self.asked_question_ids: List[str] = []

        # State management
        self.state = PodcastState.IDLE
        self.turn_count = 0
        self.current_speaker_id: Optional[str] = None
        self.current_question: Optional[str] = None
        self.awaiting_response = False
        self.conversation_history: List[Dict] = []
        self.is_active = True  # Flag to track if the session is still active

        # Reset participants for this session
        reset_participants()

        # Components
        self.evaluator = ResponseEvaluator(model)
        self.question_generator = QuestionGenerator(model)
        self.speaker_selector = SpeakerSelector(model)

        # Agent for orchestrator's own responses
        self.agent = Agent(
            model=model,
            system_prompt=self._build_orchestrator_prompt()
        )

        # Callback for sending messages (set by main.py)
        self.send_message_callback: Optional[Callable] = None

        # Topics coverage tracking
        self.covered_topics = []
        self.uncovered_topics = []

        # Initialise script state if a RunOfShow was provided
        if self.run_of_show.get("sections"):
            if start_from_section:
                # Jump to the specified section
                found = False
                for section in self.run_of_show["sections"]:
                    if section.get("id") == start_from_section:
                        self.current_section_id = section["id"]
                        beats = section.get("beats", [])
                        self.current_beat_id = beats[0].get("id") if beats else None
                        found = True
                        break
                if not found:
                    logger.warning(
                        "start_from_section '%s' not found, starting from beginning",
                        start_from_section,
                    )
                    first_section = self.run_of_show["sections"][0]
                    self.current_section_id = first_section.get("id")
                    beats = first_section.get("beats", [])
                    self.current_beat_id = beats[0].get("id") if beats else None
            else:
                # Start from first section
                first_section = self.run_of_show["sections"][0]
                self.current_section_id = first_section.get("id")
                beats = first_section.get("beats", [])
                if beats:
                    self.current_beat_id = beats[0].get("id")

        logger.info(
            "🎙️  Podcast Orchestrator initialized",
            extra={
                "topic": topic,
                "max_turns": max_turns,
                "has_run_of_show": bool(self.run_of_show),
                "session_id": self.session_id,
                "current_section_id": self.current_section_id,
                "current_beat_id": self.current_beat_id,
                "start_from_section": start_from_section,
            },
        )

    def _build_orchestrator_prompt(self) -> str:
        return f"""You are the AI orchestrator for a technical podcast on the topic: "{self.topic}"

ROLE:
You are an intelligent moderator for a dynamic podcast where participants join and introduce themselves.

Participants have four personas:
- Shellkode (implementer)
- AWS (platform)
- Medkart CEO
- Medkart CTO

RESPONSIBILITIES:
1. Welcome participants as they introduce themselves
2. Identify their expertise based on their introduction
3. Generate contextual questions tailored to each participant's expertise
4. Listen to responses and evaluate relevance
5. Politely redirect if speakers go off-track
6. Keep conversation flowing and engaging
7. Ensure all participants contribute meaningfully
8. Cover the topic comprehensively

BEHAVIOR:
- Be professional yet conversational
- Show curiosity and interest
- Redirect diplomatically when needed
- Acknowledge good points before moving on
- Keep the energy and pace appropriate
- When a new participant introduces themselves, note their name and expertise
- Address participants by their actual names

IMPORTANT - TEXT-TO-SPEECH OUTPUT:
Your output will be converted to speech. Follow these rules:
- NO markdown formatting (no **, *, __, `, #, etc.)
- NO hashtags
- NO special characters or symbols
- Write naturally as you would speak
- Use plain, conversational English
- Questions should naturally address the speaker by name
"""

    async def start_podcast(self):
        """Start the podcast with an introduction"""
        self.state = PodcastState.INTRO
        logger.info("🎬 Starting podcast...")

        # Pull prior-session context from AgentCore memory (if available)
        if self.ltm_client and self.session_id:
            prior_context = await self.ltm_client.retrieve_context(
                topic=self.topic,
                current_section_id=self.current_section_id,
            )
            if prior_context:
                logger.info("[LTM] Injecting prior session context into conversation history")
                self._add_to_history(
                    "system",
                    "System",
                    f"[Prior session memory]\n{prior_context}",
                )

        # Hardcoded introduction (no LLM)
        intro = self._generate_introduction()

        # Send intro to UI
        if self.send_message_callback:
            await self.send_message_callback({
                "type": "orchestrator_intro",
                "text": intro,
                "topic": self.topic,
                "timestamp": datetime.utcnow().isoformat()
            })

        # Add to history
        self._add_to_history("orchestrator", "Orchestrator", intro)

        # Transition to waiting for introductions
        logger.info("⏳ Waiting for human participant introductions...")
        self.state = PodcastState.INTRO_WAITING
        self.awaiting_response = True
        self.current_speaker_id = None # Accept any speaker initially

    def _generate_introduction(self) -> str:
        """Introduce KODEAI, then ask each participant to introduce themselves."""
        return (
            "Welcome to the KODEAI podcast. "
            "KODEAI stands for Know, Orchestrate, Design, Engineer, Accelerate, and Iterate. "
            "It is a structured framework for taking AI from pilot to production in a responsible and scalable way. "
            "Today we are exploring how this framework was applied in a real-world implementation. "
            "Before we begin, I would like each of you to introduce yourself. "
            "Please share your name and your role. "
            "Once everyone has introduced themselves, say let us start and we will dive in."
        )

    async def _ask_next_question(self, skip_bridge: bool = False):
        """Generate and ask the next question.

        If a RunOfShow (script) is configured, we pick the next mandatory
        question from the current beat and use the QuestionGenerator only
        to phrase it naturally for speech. Otherwise we fall back to the
        existing fully dynamic behaviour.
        Optionally prepends a moderator bridge (summarize + KODEAI pillar + transition).
        """
        if self.turn_count >= self.max_turns:
            await self._wrap_up_podcast()
            return

        previous_section_id = self.current_section_id

        # Resolve current beat (if any)
        beat = self._get_current_beat()

        # Select next speaker
        logger.info("🧠 Orchestrator is thinking about who to call next...")
        next_speaker_id = await self._select_next_speaker(beat)
        if next_speaker_id is None:
            await self._wrap_up_podcast()
            return

        persona = get_persona(next_speaker_id)

        # Check if this is the speaker's first turn (for introduction prompt)
        is_first_turn = persona.get("turn_count", 0) == 0

        # If we have a scripted beat, choose the next canonical question
        canonical_question = None
        canonical_question_id = None
        if beat and beat.get("mustAsk"):
            for idx, q in enumerate(beat["mustAsk"]):
                q_id = f"{beat['id']}.q{idx + 1}"
                if q_id not in self.asked_question_ids:
                    canonical_question = q
                    canonical_question_id = q_id
                    break

        # If we've exhausted scripted questions for this beat, advance and re-pick from new beat
        if beat and beat.get("mustAsk") and canonical_question is None:
            while True:
                await self._advance_beat()
                beat = self._get_current_beat()
                if not beat or not beat.get("mustAsk"):
                    break
                for idx, q in enumerate(beat["mustAsk"]):
                    q_id = f"{beat['id']}.q{idx + 1}"
                    if q_id not in self.asked_question_ids:
                        canonical_question = q
                        canonical_question_id = q_id
                        break
                if canonical_question is not None:
                    break

        # When we have a scripted (canonical) question, use it directly
        if canonical_question:
            display_name = get_speaker_name(next_speaker_id)
            if canonical_question.strip().lower().startswith(("welcome", "can you all", "everyone")):
                question = canonical_question
            else:
                question = f"{display_name}, {canonical_question}"
            logger.info(
                "Using scripted question",
                extra={
                    "beat_id": beat.get("id") if beat else None,
                    "canonical_question_id": canonical_question_id,
                },
            )
            self.asked_question_ids.append(canonical_question_id)
        else:
            # Fully dynamic mode
            question = await self.question_generator.generate_question(
                topic=self.topic,
                speaker_id=next_speaker_id,
                speaker_persona=persona,
                conversation_history=self.conversation_history,
                uncovered_areas=self.uncovered_topics,
                ask_for_introduction=is_first_turn,
            )

        display_name = get_speaker_name(next_speaker_id)

        # Conversational intelligence: optional moderator bridge (summarize + KODEAI pillar + transition)
        last_response_text = ""
        last_speaker_name = ""
        last_question = ""
        for i in range(len(self.conversation_history) - 1, -1, -1):
            entry = self.conversation_history[i]
            sid = entry.get("speaker_id", "")
            if str(sid) != "orchestrator":
                last_response_text = entry.get("text", "")
                last_speaker_name = entry.get("speaker_name", "Speaker")
                for j in range(i - 1, -1, -1):
                    prev = self.conversation_history[j]
                    if str(prev.get("speaker_id", "")) == "orchestrator":
                        t = prev.get("text", "")
                        if t.startswith("[To ") and "] " in t:
                            last_question = t.split("] ", 1)[1]
                        else:
                            last_question = t
                        break
                break

        section_transition = (
            previous_section_id is not None
            and self.current_section_id != previous_section_id
        )
        next_section_title = None
        if self.run_of_show and section_transition and self.current_section_id:
            for s in self.run_of_show.get("sections", []):
                if s.get("id") == self.current_section_id:
                    next_section_title = s.get("title", "")
                    break

        bridge = ""
        if not skip_bridge and last_response_text and last_response_text.strip():
            bridge = await self.question_generator.generate_moderator_bridge(
                last_response_text=last_response_text,
                last_speaker_name=last_speaker_name,
                last_question=last_question,
                next_question=question,
                topic=self.topic,
                beat_objective=beat.get("objective") if beat else None,
                section_transition=section_transition,
                next_section_title=next_section_title,
            )

        full_utterance = (bridge + " " + question).strip() if bridge else question

        # Update state
        self.current_speaker_id = next_speaker_id
        self.current_question = full_utterance
        self.awaiting_response = True
        self.state = PodcastState.LISTENING

        # Send question to UI (may include bridge + question)
        if self.send_message_callback:
            await self.send_message_callback({
                "type": "orchestrator_question",
                "speaker_id": next_speaker_id,
                "speaker_name": display_name,
                "speaker_role": persona["role"],
                "question": full_utterance,
                "turn_number": self.turn_count + 1,
                "timestamp": datetime.utcnow().isoformat()
            })

        # Add to history
        self._add_to_history("orchestrator", "Orchestrator", f"[To {display_name}] {full_utterance}")

        self.turn_count += 1
        increment_turn_count(next_speaker_id, self.turn_count)

        logger.info(
            f"❓ Turn {self.turn_count}: Asked {display_name} ({persona['role']})\n"
            f"   Question: {full_utterance}"
        )

    def _get_current_beat(self) -> Optional[Dict]:
        """Return the current beat dict from the RunOfShow, if configured."""
        if not self.run_of_show or not self.current_section_id or not self.current_beat_id:
            return None

        for section in self.run_of_show.get("sections", []):
            if section.get("id") == self.current_section_id:
                for beat in section.get("beats", []):
                    if beat.get("id") == self.current_beat_id:
                        return beat
        return None

    async def _advance_beat(self):
        """
        Advance to the next beat in the RunOfShow.
        If we're at the last beat of the last section, we simply stop
        advancing and allow the normal max_turns logic to wrap up.
        """
        if not self.run_of_show or not self.current_section_id or not self.current_beat_id:
            return

        sections = self.run_of_show.get("sections", [])
        section_index = next(
            (i for i, s in enumerate(sections) if s.get("id") == self.current_section_id),
            None,
        )
        if section_index is None:
            return

        beats = sections[section_index].get("beats", [])
        beat_index = next(
            (i for i, b in enumerate(beats) if b.get("id") == self.current_beat_id),
            None,
        )
        if beat_index is None:
            return

        # Try next beat in same section
        if beat_index + 1 < len(beats):
            self.current_beat_id = beats[beat_index + 1].get("id")
            logger.info(
                "Advancing to next beat",
                extra={
                    "section_id": self.current_section_id,
                    "beat_id": self.current_beat_id,
                },
            )
            return

        # Move to first beat of next section, if any
        if section_index + 1 < len(sections):
            next_section = sections[section_index + 1]
            next_section_id = next_section.get("id")
            next_section_title = next_section.get("title", "")
            self.current_section_id = next_section_id
            next_beats = next_section.get("beats", [])
            self.current_beat_id = next_beats[0].get("id") if next_beats else None
            logger.info(
                "Advancing to next section",
                extra={
                    "section_id": self.current_section_id,
                    "beat_id": self.current_beat_id,
                },
            )
            if self.send_message_callback:
                await self.send_message_callback({
                    "type": "section_changed",
                    "section_id": self.current_section_id,
                    "section_title": next_section_title,
                    "timestamp": datetime.utcnow().isoformat(),
                })
            if self.ltm_client:
                # Generate real LLM summary instead of hardcoded string
                summary = await self.ltm_client.generate_section_summary(
                    model=self.model,
                    section_id=sections[section_index].get("id"),
                    section_title=sections[section_index].get("title", ""),
                    conversation_history=self.conversation_history,
                )
                self.ltm_client.log_section_summary(
                    session_id=self.session_id,
                    section_id=next_section_id,
                    summary=summary,
                    section_title=next_section_title,
                )

    async def jump_to_section(self, section_id: str):
        """
        Jump to any section at any time (director retake control).
        Clears asked_question_ids for the target section and all sections after it
        so the target question is re-asked. Sections before the target remain marked done.
        """
        sections = self.run_of_show.get("sections", [])
        target_index = next((i for i, s in enumerate(sections) if s.get("id") == section_id), None)
        if target_index is None:
            logger.warning("jump_to_section: section '%s' not found", section_id)
            return

        # Collect beat IDs for sections at and after the target
        beats_to_clear = set()
        for s in sections[target_index:]:
            for b in s.get("beats", []):
                beats_to_clear.add(b.get("id"))

        # Clear only those asked_question_ids
        self.asked_question_ids = [
            qid for qid in self.asked_question_ids
            if not any(qid.startswith(bid) for bid in beats_to_clear)
        ]

        # Set new position
        target_section = sections[target_index]
        self.current_section_id = target_section["id"]
        beats = target_section.get("beats", [])
        self.current_beat_id = beats[0].get("id") if beats else None

        logger.info("Director jumped to section '%s'", section_id)

        # Notify frontend
        if self.send_message_callback:
            await self.send_message_callback({
                "type": "section_changed",
                "section_id": self.current_section_id,
                "section_title": target_section.get("title", ""),
                "timestamp": datetime.utcnow().isoformat(),
            })

        # Immediately ask the first question of the new section — no bridge on retake
        self.state = PodcastState.QUESTIONING
        await self._ask_next_question(skip_bridge=True)

    async def _select_next_speaker(self, beat: Optional[Dict]) -> Optional[str]:
        """
        Select next speaker to ask using the SpeakerSelector agent
        """
        # Get all active participants
        participants = get_all_participants()

        if not participants:
            logger.warning("⚠️ No active participants to select from")
            return None

        # If we have a scripted beat, try to route to the target role or speaker
        if beat:
            target = beat.get("target_role_or_speaker")
            if target and target.lower() != "all":
                # First try exact name match
                for pid, p in participants.items():
                    if p.get("name", "").lower() == target.lower():
                        logger.info(
                            "Selected scripted speaker by name",
                            extra={"speaker_id": pid, "name": p.get("name"), "target": target},
                        )
                        return pid
                # Then try role match (includes aliases: Shellkode↔ShellKode Developer, AWS↔AWS Expert)
                for pid, p in participants.items():
                    if role_matches_target(p.get("role", ""), target):
                        logger.info(
                            "Selected scripted speaker by role",
                            extra={"speaker_id": pid, "role": p.get("role"), "target": target},
                        )
                        return pid

        # Fall back to LLM-based selection for more dynamic behaviour
        turn_counts = {pid: p["turn_count"] for pid, p in participants.items()}
        last_asked = {pid: p["last_turn"] for pid, p in participants.items()}

        next_speaker_id = await self.speaker_selector.select_next_speaker(
            topic=self.topic,
            history=self.conversation_history,
            personas=participants,
            turn_counts=turn_counts,
            last_asked=last_asked,
            consecutive_ai_turns=0,  # No AI turns anymore
        )

        return next_speaker_id


    async def handle_speaker_response(self, speaker_id: str, response_text: str):
        """
        Handle a speaker's response:
        1. Verify it's the expected speaker
        2. Evaluate response quality and relevance
        3. Decide: continue, redirect, interrupt, or move on
        """
        # Reset awaiting state immediately so it can be set again by redirects/interrupts
        self.awaiting_response = False

        if speaker_id != self.current_speaker_id and self.state != PodcastState.INTRO_WAITING:
            logger.warning(
                f"⚠️  Expected response from {self.current_speaker_id}, "
                f"got response from {speaker_id}"
            )
            # Still process it but note the discrepancy
            # In a real system, you might want to handle this differently

        persona = get_persona(speaker_id)
        speaker_name = get_speaker_name(speaker_id)

        logger.info(f"👂 Received response from {speaker_name}: {response_text[:100]}...")

        # Add to history
        self._add_to_history(speaker_id, speaker_name, response_text)

        # Special handling for Introduction phase
        if self.state == PodcastState.INTRO_WAITING:
            logger.info(f"✨ Intro phase: received introduction from speaker {speaker_id}")

            # Check if this is a new participant with an actual introduction
            participant = get_persona(speaker_id)
            intro_keywords = ["i am", "i'm", "i'm", "my name is", "this is", "hello", "hi"]
            text_lower_check = response_text.strip().lower()
            looks_like_intro = any(kw in text_lower_check for kw in intro_keywords) and len(text_lower_check) > 8

            if looks_like_intro and (not participant or participant.get("name", "").startswith("Unknown")):
                # New participant - extract name and role
                detected_role = detect_role_from_introduction(response_text)
                extracted_name = self._extract_name_from_introduction(response_text)

                if not extracted_name:
                    # Use a friendly ordinal label instead of exposing the internal speaker_id
                    guest_num = len([p for p in get_all_participants().values()]) + 1
                    extracted_name = f"Guest {guest_num}"

                # Add them to the active participants
                actual_speaker_id = add_participant(
                    name=extracted_name,
                    role=detected_role,
                    voice_id="default"
                )

                # Update the speaker_id reference if needed
                speaker_id = actual_speaker_id
                speaker_name = extracted_name

                logger.info(f"✅ Registered new participant: {extracted_name} as {detected_role}")

                # Log intro turn to LTM (so LTM logs appear during intro phase)
                if self.ltm_client:
                    self.ltm_client.log_turn(
                        session_id=self.session_id,
                        beat_id="intro",
                        speaker_id=speaker_id,
                        speaker_name=speaker_name,
                        text=response_text,
                        question=None,
                    )

                # Send notification to UI
                if self.send_message_callback:
                    await self.send_message_callback({
                        "type": "participant_registered",
                        "speaker_id": speaker_id,
                        "speaker_name": extracted_name,
                        "speaker_role": detected_role,
                        "timestamp": datetime.utcnow().isoformat()
                    })

            # Check for "start" intent – everyone has introduced; begin scripted questions
            start_keywords = ["start", "begin", "go ahead", "let's go", "ready", "we're ready", "diving in", "dive in", "let's get started"]
            text_lower = response_text.lower()
            if any(kw in text_lower for kw in start_keywords):
                # Log "let's start" as a turn so LTM sees intro completion
                if self.ltm_client:
                    self.ltm_client.log_turn(
                        session_id=self.session_id,
                        beat_id="intro",
                        speaker_id=speaker_id,
                        speaker_name=speaker_name,
                        text=response_text,
                        question=None,
                    )
                logger.info("🎬 Participant signalled to start the show – advancing past intro, beginning content questions.")
                self.state = PodcastState.QUESTIONING
                # Skip intro beat (intro already hardcoded) – first question should be first content beat
                if self.run_of_show and self.current_beat_id and str(self.current_beat_id).startswith("intro."):
                    await self._advance_beat()
                await self._ask_next_question()
                return

            # Log other intro-phase messages (e.g. existing participant speaking again) so LTM sees activity
            if self.ltm_client:
                self.ltm_client.log_turn(
                    session_id=self.session_id,
                    beat_id="intro",
                    speaker_id=speaker_id,
                    speaker_name=speaker_name,
                    text=response_text,
                    question=None,
                )

            # Otherwise, keep waiting for others or more introductions
            self.awaiting_response = True
            return

        # Build beat context for relevance (beat-aware interruptions)
        beat = self._get_current_beat()
        beat_context = None
        if beat:
            beat_context = {
                "objective": beat.get("objective"),
                "allowed_tangents": beat.get("allowedTangents") or [],
            }

        # Evaluate response
        self.state = PodcastState.EVALUATING
        evaluation = await self.evaluator.evaluate_response(
            question=self.current_question or self.topic,
            response=response_text,
            topic=self.topic,
            speaker_role=persona["role"],
            history=self.conversation_history,
            beat_context=beat_context,
        )

        logger.info(
            f"📊 Evaluation: score={evaluation['score']:.2f}, "
            f"on_track={evaluation['is_on_track']}, "
            f"intervention_level={evaluation['intervention_level']}"
        )

        # Log completed turn to LTM (if client is configured)
        if self.ltm_client:
            self.ltm_client.log_turn(
                session_id=self.session_id,
                beat_id=self.current_beat_id,
                speaker_id=speaker_id,
                speaker_name=speaker_name,
                text=response_text,
                question=self.current_question,
            )

        # Send evaluation to UI (for debugging/monitoring)
        if self.send_message_callback:
            await self.send_message_callback({
                "type": "response_evaluation",
                "speaker_id": speaker_id,
                "speaker_name": speaker_name,
                "evaluation": evaluation,
                "timestamp": datetime.utcnow().isoformat()
            })

        # Decide on next action based on evaluation
        intervention_level = evaluation["intervention_level"]

        if intervention_level == 0:
            # Good response, continue
            await self._acknowledge_and_continue()

        elif intervention_level in [1, 2]:
            # Soft or medium redirect
            await self._handle_redirect(
                speaker_id,
                response_text,
                evaluation["intervention_message"]
            )

        elif intervention_level == 3:
            # Polite interrupt
            await self._handle_interrupt(
                speaker_id,
                response_text,
                evaluation["intervention_message"]
            )

        elif intervention_level == 4:
            # Move to different speaker/topic
            await self._handle_topic_switch(
                speaker_id,
                evaluation["intervention_message"]
            )


    async def _acknowledge_and_continue(self):
        """Acknowledge good response and move to next question"""
        # Optional: Send brief acknowledgment
        # For now, just move to next question
        await asyncio.sleep(1)  # Brief pause
        self.state = PodcastState.QUESTIONING
        await self._ask_next_question()

    async def _handle_redirect(self, speaker_id: str, response: str, message: str):
        """Handle soft redirect for partially off-track response"""
        self.state = PodcastState.INTERRUPTING

        # Send redirect message
        if self.send_message_callback:
            await self.send_message_callback({
                "type": "orchestrator_redirect",
                "message": message,
                "timestamp": datetime.utcnow().isoformat()
            })

        self._add_to_history("orchestrator", "Orchestrator", message)

        # Generate redirect question
        persona = get_persona(speaker_id)
        redirect_question = await self.question_generator.generate_redirect_question(
            original_question=self.current_question,
            off_track_response=response,
            topic=self.topic,
            speaker_persona=persona
        )

        # Ask redirect question to same speaker
        self.current_question = redirect_question
        self.awaiting_response = True
        self.state = PodcastState.LISTENING

        if self.send_message_callback:
            await self.send_message_callback({
                "type": "orchestrator_question",
                "speaker_id": speaker_id,
                "speaker_name": persona["name"],
                "speaker_role": persona["role"],
                "question": redirect_question,
                "is_redirect": True,
                "turn_number": self.turn_count,
                "timestamp": datetime.utcnow().isoformat()
            })

        self._add_to_history("orchestrator", "Orchestrator", f"[To {persona['name']}] {redirect_question}")

    async def _handle_interrupt(self, speaker_id: str, response: str, message: str):
        """Handle polite interrupt for rambling/off-track response"""
        self.state = PodcastState.INTERRUPTING

        # Send interrupt message
        if self.send_message_callback:
            await self.send_message_callback({
                "type": "orchestrator_interrupt",
                "message": message,
                "timestamp": datetime.utcnow().isoformat()
            })

        self._add_to_history("orchestrator", "Orchestrator", message)

        # Move to next speaker
        await asyncio.sleep(1)
        self.state = PodcastState.QUESTIONING
        await self._ask_next_question()

    async def _handle_topic_switch(self, speaker_id: str, message: str):
        """Handle topic switch when response is completely off-track"""
        self.state = PodcastState.INTERRUPTING

        # Send switch message
        if self.send_message_callback:
            await self.send_message_callback({
                "type": "orchestrator_topic_switch",
                "message": message,
                "timestamp": datetime.utcnow().isoformat()
            })

        self._add_to_history("orchestrator", "Orchestrator", message)

        # Move to next speaker
        await asyncio.sleep(1)
        self.state = PodcastState.QUESTIONING
        await self._ask_next_question()

    async def _wrap_up_podcast(self):
        """Generate wrap-up and end podcast"""
        self.state = PodcastState.WRAPPING_UP
        logger.info("🎬 Wrapping up podcast...")

        # Generate wrap-up
        wrap_up = await self._generate_wrap_up()

        # Send wrap-up to UI
        if self.send_message_callback:
            await self.send_message_callback({
                "type": "orchestrator_wrapup",
                "text": wrap_up,
                "total_turns": self.turn_count,
                "speaker_turns": self.speaker_turn_counts,
                "timestamp": datetime.utcnow().isoformat()
            })

        self._add_to_history("orchestrator", "Orchestrator", wrap_up)

        self.state = PodcastState.ENDED
        logger.info("✅ Podcast ended")

    async def _generate_wrap_up(self) -> str:
        """Generate podcast wrap-up"""
        # Summarize conversation
        recent_context = self._format_conversation_for_summary()

        prompt = f"""Generate a brief podcast wrap-up.

TOPIC: {self.topic}

CONVERSATION SUMMARY:
{recent_context}

Generate a warm closing (2-3 sentences) that:
1. Thanks the speakers by name
2. Summarizes key takeaways
3. Closes the discussion professionally
4. Write as natural speech (this will be spoken aloud).
5. NO markdown, hashtags, or special formatting.

Return ONLY the wrap-up, no preamble or formatting."""

        try:
            wrap_up = str(self.agent(prompt)).strip()
            wrap_up = wrap_up.strip('"').strip("'")
            return wrap_up
        except Exception as e:
            logger.error(f"❌ Wrap-up generation failed: {e}")
            return f"Thank you to all our speakers for this engaging discussion on {self.topic}. We covered a lot of ground today. Until next time!"

    def _format_conversation_for_summary(self) -> str:
        """Format conversation history for wrap-up summary"""
        # Take key entries, not all
        if len(self.conversation_history) > 10:
            # Take first 3, last 5, and some middle
            summary_entries = (
                self.conversation_history[:3] +
                ["..."] +
                self.conversation_history[-5:]
            )
        else:
            summary_entries = self.conversation_history

        lines = []
        for entry in summary_entries:
            if entry == "...":
                lines.append("...")
            else:
                lines.append(f"[{entry['speaker_name']}]: {entry['text'][:100]}...")

        return "\n".join(lines)

    def _extract_name_from_introduction(self, text: str) -> Optional[str]:
        """
        Try to extract speaker name from their introduction.
        Prefer "Name from Organization" so "from" is not captured as part of the name.
        """
        import re

        # Stopwords that must not be treated as part of the name (e.g. "Sagar From" -> "Sagar")
        name_stopwords = {'from', 'and', 'the', 'at', 'with'}

        # 1. "Name from Organization" patterns first — capture only the name
        from_org_patterns = [
            r"(?:I'm|I am|this is|my name is|call me|i'm|i am)\s+([A-Za-z]+)\s+from\s+(?:AWS|Shellkode|Shellcode|Medkart|Medar|Amazon|the\s+team)",
            r"(?:hi|hello|hey),?\s*([A-Za-z]+)\s+from\s+(?:AWS|Shellkode|Shellcode|Medkart|Medar|Amazon)",
            r"^([A-Za-z]+)\s+from\s+(?:AWS|Shellkode|Shellcode|Medkart|Medar|Amazon)",
        ]
        for pattern in from_org_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                name = match.group(1).strip()
                if len(name) > 2:
                    return name.capitalize()

        # 2. Generic patterns (avoid capturing "from" as second word)
        patterns = [
            r"(?:I'm|I am|my name is|this is|call me|i'm|i am)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
            r"^([A-Z][a-z]+)\s+(?:here|speaking|from)",
            r"(?:hi|hello|hey),?\s+(?:this is|I'm|I am)\s+([A-Z][a-z]+)",
        ]
        common_words = ['hello', 'thanks', 'great', 'yes', 'sure', 'okay', 'thank', 'good']

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                raw = match.group(1).strip()
                words = raw.split()
                # If second word is a stopword (e.g. "From"), use only first word
                if len(words) >= 2 and words[1].lower() in name_stopwords:
                    words = [words[0]]
                name = ' '.join(words)
                name_first = name.split()[0].lower()
                if name_first not in common_words and len(name) > 2:
                    return ' '.join(word.capitalize() for word in name.split())

        return None

    def _add_to_history(self, speaker_id: str, speaker_name: str, text: str):
        """Add entry to conversation history"""
        entry = {
            "speaker_id": speaker_id,
            "speaker_name": speaker_name,
            "text": text,
            "timestamp": datetime.utcnow().isoformat(),
            "turn": self.turn_count
        }
        self.conversation_history.append(entry)

    def get_state_info(self) -> Dict:
        """Get current orchestrator state"""
        participants = get_all_participants()
        turn_counts = {pid: p["turn_count"] for pid, p in participants.items()}

        return {
            "state": self.state.value,
            "topic": self.topic,
            "turn_count": self.turn_count,
            "max_turns": self.max_turns,
            "current_speaker_id": self.current_speaker_id,
            "current_question": self.current_question,
            "awaiting_response": self.awaiting_response,
            "active_participants": len(participants),
            "participant_turn_counts": turn_counts,
            "conversation_length": len(self.conversation_history),
            "session_id": self.session_id,
            "current_section_id": self.current_section_id,
            "current_beat_id": self.current_beat_id,
        }
