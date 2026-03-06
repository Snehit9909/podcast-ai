"""
Question generator for creating contextual questions based on topic and persona.
Includes KODEAI pillars and moderator bridge for conversational intelligence.
"""
import logging
from typing import List, Dict, Optional
from strands.models import BedrockModel
from strands import Agent

logger = logging.getLogger("question_generator")

# KODEAI pillars: map speaker content to these for moderator bridge (summarize + connect)
KODEAI_PILLARS = [
    {"name": "Know", "description": "Knowledge, readiness, understanding"},
    {"name": "Orchestrate", "description": "Orchestration, workflow, coordination"},
    {"name": "Design", "description": "Architecture, design decisions"},
    {"name": "Engineer", "description": "Implementation, engineering, build"},
    {"name": "Accelerate", "description": "Acceleration, scale, speed, mitigation of cost/risk under scale"},
]

class QuestionGenerator:
    """
    Generates contextual questions for podcast speakers based on:
    - Main topic
    - Speaker persona
    - Conversation history
    - Uncovered areas
    """

    def __init__(self, model: BedrockModel):
        self.model = model
        self.agent = Agent(
            model=model,
            system_prompt=self._build_system_prompt()
        )

    def _build_system_prompt(self) -> str:
        return """You are a professional podcast host question generator.

Your role is to create engaging, contextual questions that:
1. Are tailored to the speaker's expertise and role
2. Keep the conversation focused on the main topic
3. Explore different angles and perspectives
4. Build on previous discussion points
5. Are clear, concise, and open-ended

Generate questions that encourage substantive responses while keeping the podcast flowing naturally.

IMPORTANT - TEXT-TO-SPEECH OUTPUT:
Your questions will be spoken aloud via text-to-speech. Follow these rules:
- NO markdown formatting (no **, *, __, `, #, etc.)
- NO hashtags or special characters
- Write naturally as you would speak in a conversation
- Questions should naturally address the speaker by name
- Use conversational English"""

    async def generate_question(
        self,
        topic: str,
        speaker_id: str,
        speaker_persona: Dict,
        conversation_history: List[Dict],
        uncovered_areas: List[str] = None,
        ask_for_introduction: bool = False
    ) -> str:
        """
        Generate a contextual question for the speaker

        Args:
            topic: Main podcast topic
            speaker_id: ID of speaker to ask
            speaker_persona: Persona dict with role, expertise, etc.
            conversation_history: Recent conversation entries
            uncovered_areas: Topics not yet covered
            ask_for_introduction: If True, prompt speaker to introduce themselves

        Returns:
            Generated question string
        """
        # Build context from conversation history (wider window for clarifications / "going back")
        recent_context = self._format_conversation_history(conversation_history, last_n=10)

        # Build persona context
        persona_context = self._format_persona_context(speaker_persona)

        # Build uncovered areas context
        uncovered_context = ""
        if uncovered_areas:
            uncovered_context = f"\n\nAreas not yet covered:\n" + "\n".join(f"- {area}" for area in uncovered_areas)

        # Get speaker display name (role if name not known)
        from speaker_personas import get_speaker_name
        speaker_display = get_speaker_name(speaker_id)

        # Add introduction prompt if this is first question
        intro_instruction = ""
        if ask_for_introduction:
            intro_instruction = "\n6. Ask them to briefly introduce themselves (name and background) before answering"

        prompt = f"""Generate a question for the podcast.

MAIN TOPIC: {topic}

SPEAKER TO ASK: {speaker_display} ({speaker_persona['role']})
{persona_context}

RECENT CONVERSATION:
{recent_context}{uncovered_context}

Generate ONE clear, engaging question that:
1. Is tailored to the {speaker_persona['role']}'s expertise
2. Relates to the main topic: {topic}
3. Builds on or explores a new angle from the recent conversation (use full context so you can reference earlier points if relevant)
4. Is open-ended and encourages a substantive response
5. Is concise (1-2 sentences maximum)
6. Naturally addresses {speaker_display} by name at the beginning
7. Written as natural speech (will be spoken via text-to-speech)
8. NO markdown, hashtags, or special formatting{intro_instruction}

Example format: "{speaker_display}, as an {speaker_persona['role'].lower()}, how would you..."

Return ONLY the question, no preamble, quotes, or explanation."""

        try:
            result = str(self.agent(prompt)).strip()
            # Clean up any extra formatting
            question = result.strip('"').strip("'").strip()

            logger.info(f"✨ Generated question for {speaker_display}: {question}")
            return question

        except Exception as e:
            logger.error(f"❌ Question generation failed: {e}", exc_info=True)
            # Fallback to generic question
            return self._generate_fallback_question(topic, speaker_persona)

    async def generate_followup_question(
        self,
        original_question: str,
        response: str,
        topic: str,
        speaker_persona: Dict
    ) -> str:
        """
        Generate a follow-up question based on a previous response
        """
        speaker_name = speaker_persona.get('name', 'Speaker')
        prompt = f"""Generate a follow-up question for the podcast.

MAIN TOPIC: {topic}

SPEAKER: {speaker_name} ({speaker_persona['role']})

PREVIOUS QUESTION: {original_question}

SPEAKER'S RESPONSE: {response}

Generate ONE concise follow-up question that:
1. Digs deeper into their response
2. Clarifies or expands on an interesting point they raised
3. Stays relevant to {topic}
4. Is appropriate for {speaker_persona['role']}
5. Addresses {speaker_name} by name naturally
6. Written as natural speech (will be spoken via text-to-speech)
7. NO markdown, hashtags, or special formatting

Return ONLY the question, no preamble or quotes."""

        try:
            result = str(self.agent(prompt)).strip()
            question = result.strip('"').strip("'").strip()

            logger.info(f"✨ Generated follow-up for {speaker_name}: {question}")
            return question

        except Exception as e:
            logger.error(f"❌ Follow-up generation failed: {e}", exc_info=True)
            speaker_name = speaker_persona.get('name', 'Speaker')
            return f"{speaker_name}, could you elaborate more on that aspect of {topic}?"

    async def generate_redirect_question(
        self,
        original_question: str,
        off_track_response: str,
        topic: str,
        speaker_persona: Dict
    ) -> str:
        """
        Generate a redirect question to bring conversation back on track
        """
        speaker_name = speaker_persona.get('name', 'Speaker')
        prompt = f"""The speaker went off-track. Generate a polite redirect question.

MAIN TOPIC: {topic}

SPEAKER: {speaker_name} ({speaker_persona['role']})

ORIGINAL QUESTION: {original_question}

OFF-TRACK RESPONSE: {off_track_response}

Generate a redirect question that:
1. Politely acknowledges their point
2. Refocuses on the original question or {topic}
3. Is diplomatic and maintains good conversation flow
4. Gives them a chance to address the core topic
5. Addresses {speaker_name} by name naturally
6. Written as natural speech (will be spoken via text-to-speech)
7. NO markdown, hashtags, or special formatting

Return ONLY the redirect question, no preamble or quotes."""

        try:
            result = str(self.agent(prompt)).strip()
            question = result.strip('"').strip("'").strip()

            logger.info(f"✨ Generated redirect for {speaker_name}: {question}")
            return question

        except Exception as e:
            logger.error(f"❌ Redirect generation failed: {e}", exc_info=True)
            return f"{speaker_name}, let me refocus the question. {original_question}"

    async def generate_moderator_bridge(
        self,
        last_response_text: str,
        last_speaker_name: str,
        last_question: str,
        next_question: str,
        topic: str,
        beat_objective: Optional[str] = None,
        section_transition: bool = False,
        next_section_title: Optional[str] = None,
    ) -> str:
        """
        Generate a 1-2 sentence moderator bridge: summarize what was said, connect to KODEAI pillar,
        optionally surface tension, optionally transition segment. Return empty string on first turn or failure.
        """
        if not last_response_text or not last_response_text.strip():
            return ""

        pillars_text = "\n".join(
            f"- {p['name']}: {p['description']}" for p in KODEAI_PILLARS
        )

        transition_instruction = ""
        if section_transition:
            transition_instruction = (
                f" Then add a smooth transition to the next segment"
                f"{f' ({next_section_title})' if next_section_title else ''}"
                f', e.g. "I\'d like to move to Orchestration." or "That addresses Design. Let\'s move to the next topic."'
            )

        prompt = f"""You are a podcast moderator. Produce a SHORT bridge (1-2 sentences) spoken before the next question.

KODEAI PILLARS (map the speaker's content to the most relevant one):
{pillars_text}

LAST QUESTION ASKED: {last_question}
SPEAKER ({last_speaker_name}) RESPONSE: {last_response_text[:600]}{"..." if len(last_response_text) > 600 else ""}

NEXT QUESTION (you are leading into this): {next_question[:200]}{"..." if len(next_question) > 200 else ""}

TOPIC: {topic}
{f"CURRENT BEAT OBJECTIVE: {beat_objective}" if beat_objective else ""}

Your bridge must:
1. Briefly summarize what {last_speaker_name} just said in general terms.
2. Map it to the most relevant KODEAI pillar (e.g. "What you've described maps to cost volatility under scale." or "That addresses Design.").
3. If the response suggests risk, contradiction, or something unresolved, briefly name it (e.g. "That raises the issue of X.").
4. Keep it natural and conversational, not robotic.{transition_instruction}

STRICT OUTPUT RULES:
- 1-2 sentences only.
- Natural speech for text-to-speech. NO markdown, hashtags, or quotes.
- Do NOT repeat or paraphrase the next question — you are only leading into it.
- Do NOT mention specific product names, company names, customer counts, store numbers, or any metrics from the transcript.
- Return ONLY the bridge, no preamble."""

        try:
            result = str(self.agent(prompt)).strip()
            bridge = result.strip('"').strip("'").strip()
            if bridge:
                logger.info(f"✨ Generated moderator bridge: {bridge[:80]}...")
            return bridge if bridge else ""
        except Exception as e:
            logger.error(f"❌ Moderator bridge generation failed: {e}", exc_info=True)
            return ""

    def _format_conversation_history(self, history: List[Dict], last_n: int = 5) -> str:
        """Format recent conversation history for context"""
        if not history:
            return "(Beginning of conversation)"

        recent = history[-last_n:] if len(history) > last_n else history
        lines = []
        for entry in recent:
            speaker_name = entry.get("speaker_name", "Unknown")
            text = entry.get("text", "")
            lines.append(f"[{speaker_name}]: {text}")

        return "\n".join(lines)

    def _format_persona_context(self, persona: Dict) -> str:
        """Format persona details for context"""
        lines = []

        if "expertise" in persona:
            expertise = ", ".join(persona["expertise"][:3])  # Top 3
            lines.append(f"Expertise: {expertise}")

        if "traits" in persona:
            traits = ", ".join(persona["traits"][:2])  # Top 2
            lines.append(f"Traits: {traits}")

        if "question_style" in persona:
            lines.append(f"Question style: {persona['question_style']}")

        return "\n".join(lines)

    def _generate_fallback_question(self, topic: str, persona: Dict) -> str:
        """Generate a simple fallback question if AI generation fails"""
        role = persona.get("role", "expert")

        fallback_questions = [
            f"What's your perspective on {topic}?",
            f"How would you approach {topic} in your work?",
            f"What challenges do you see with {topic}?",
            f"Can you share your experience with {topic}?",
        ]

        # Simple rotation based on persona id
        persona_id = int(persona.get("id", "0"))
        return fallback_questions[persona_id % len(fallback_questions)]
