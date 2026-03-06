"""
AgentCore LTM (Long-Term Memory) client for podcast agent.

Memory resource
---------------
Memory ID:  AGENTCORE_MEMORY_ID  (from .env)
Actor ID:   AGENTCORE_ACTOR_ID   (default: podcast_agent_actor)

Active strategies (created by add_ltm_strategies.py)
-----------------------------------------------------
  FactExtractor      SEMANTIC        /facts/{actorId}/
  PreferenceLearner  USER_PREFERENCE /preferences/{actorId}/
  SessionSummarizer  SUMMARIZATION   /summaries/{actorId}/{sessionId}/

Runtime flow
------------
1. log_turn()            → create_event() per speaker response
2. log_section_summary() → create_event() with section summary text
3. retrieve_context()    → retrieve_memory_records() at session start

AgentCore processes events asynchronously; retrieved records reflect
facts / summaries extracted from past sessions.
"""

import asyncio
import logging
import os
from datetime import datetime, timezone
from typing import Dict, List, Optional

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger("podcast_agent")

AGENTCORE_MEMORY_ID = os.getenv("AGENTCORE_MEMORY_ID", "")
AGENTCORE_ACTOR_ID  = os.getenv("AGENTCORE_ACTOR_ID", "podcast_agent_actor")
AWS_REGION          = os.getenv("AWS_REGION", "ap-south-1")

# Namespace roots (AgentCore replaces {actorId}/{sessionId} server-side
# when processing events; we use the literal templates when retrieving)
_NS_FACTS    = f"/facts/{AGENTCORE_ACTOR_ID}/"
_NS_PREFS    = f"/preferences/{AGENTCORE_ACTOR_ID}/"


def _runtime_client():
    return boto3.client("bedrock-agentcore", region_name=AWS_REGION)


class AgentCoreLTMClient:
    """
    Full runtime integration with Bedrock AgentCore Memory.

    Write path  : create_event() — one call per speaker turn / section summary.
    Read path   : retrieve_memory_records() — called at session start to inject
                  relevant facts from prior sessions into the orchestrator context.
    """

    def __init__(
        self,
        memory_id: Optional[str] = None,
        actor_id: Optional[str] = None,
    ):
        self.memory_id = memory_id or AGENTCORE_MEMORY_ID
        self.actor_id  = actor_id  or AGENTCORE_ACTOR_ID
        self._client   = _runtime_client() if self.memory_id else None
        logger.info(
            "[LTM] Client initialised | memory_id=%s actor_id=%s",
            self.memory_id or "(not set)",
            self.actor_id,
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _create_event(self, session_id: str, payload: List[Dict]) -> bool:
        """
        Write a list of conversational payload items to AgentCore Memory.
        Each item must be: {"conversational": {"role": "user"|"assistant",
                                               "content": {"text": "..."}}}
        Returns True on success, False on error.
        """
        if not self._client or not self.memory_id:
            return False
        try:
            self._client.create_event(
                memoryId=self.memory_id,
                actorId=self.actor_id,
                sessionId=session_id,
                eventTimestamp=datetime.now(timezone.utc),
                payload=payload,
            )
            return True
        except ClientError as e:
            logger.warning("[LTM] create_event failed: %s", e)
            return False

    # ------------------------------------------------------------------
    # Write: turns
    # ------------------------------------------------------------------

    def log_turn(
        self,
        session_id: Optional[str],
        beat_id: Optional[str],
        speaker_id: str,
        speaker_name: str,
        text: str,
        question: Optional[str] = None,
    ) -> None:
        """
        Write a completed speaker turn to AgentCore Memory.
        Creates one event with the orchestrator question (assistant role)
        followed by the speaker's answer (user role).
        """
        if not session_id:
            logger.debug("[LTM] log_turn skipped — no session_id")
            return

        logger.info(
            "[LTM] log_turn | session=%s beat=%s speaker=%s len=%d",
            session_id, beat_id, speaker_name, len(text),
        )

        payload: List[Dict] = []
        if question:
            payload.append({
                "conversational": {
                    "role": "ASSISTANT",
                    "content": {"text": question},
                }
            })

        # Prefix the speaker name so AgentCore extracts attributed facts
        payload.append({
            "conversational": {
                "role": "USER",
                "content": {"text": f"[{speaker_name}] {text}"},
            }
        })

        ok = self._create_event(session_id, payload)
        if ok:
            logger.debug("[LTM] Turn written to AgentCore | session=%s speaker=%s", session_id, speaker_name)

    # ------------------------------------------------------------------
    # Write: section summaries
    # ------------------------------------------------------------------

    def log_section_summary(
        self,
        session_id: Optional[str],
        section_id: str,
        summary: str,
        section_title: Optional[str] = None,
    ) -> None:
        """
        Write a section-completion summary event to AgentCore Memory.
        The SessionSummarizer strategy will consolidate this into the
        session summary namespace for future retrieval.
        """
        if not session_id:
            logger.debug("[LTM] log_section_summary skipped — no session_id")
            return

        logger.info(
            "[LTM] log_section_summary | session=%s section=%s title=%s",
            session_id, section_id, section_title,
        )

        label = section_title or section_id
        payload = [{
            "conversational": {
                "role": "ASSISTANT",
                "content": {
                    "text": (
                        f"[Section Complete: {label}] {summary}"
                    ),
                },
            }
        }]

        ok = self._create_event(session_id, payload)
        if ok:
            logger.debug("[LTM] Section summary written to AgentCore | section=%s", section_id)

    # ------------------------------------------------------------------
    # Read: retrieve context at session start
    # ------------------------------------------------------------------

    async def retrieve_context(
        self,
        topic: str,
        current_section_id: Optional[str] = None,
        top_k: int = 5,
    ) -> str:
        """
        Retrieve relevant memory records from AgentCore for the given topic.
        Called at session start so the orchestrator knows what was already
        discussed in prior sessions (useful for restart-from-section flow).

        Returns a plain-text context block, empty string if nothing found.
        """
        if not self._client or not self.memory_id:
            return ""

        query = topic
        if current_section_id:
            query = f"{topic} section {current_section_id}"

        loop = asyncio.get_event_loop()
        records = await loop.run_in_executor(
            None,
            lambda: self._fetch_memory_records(query, top_k),
        )

        if not records:
            logger.info("[LTM] No prior memory records found for query: %s", query)
            return ""

        lines = [f"[Prior session context — {len(records)} record(s) retrieved]"]
        for r in records:
            content = r.get("content", {}).get("text", "").strip()
            score   = r.get("score", 0.0)
            if content:
                lines.append(f"- (relevance {score:.2f}) {content}")

        context = "\n".join(lines)
        logger.info("[LTM] Retrieved %d memory records for session context", len(records))
        return context

    def _fetch_memory_records(self, query: str, top_k: int) -> List[Dict]:
        """Synchronous helper — run in executor to avoid blocking the event loop."""
        results: List[Dict] = []
        for namespace in [_NS_FACTS, _NS_PREFS]:
            try:
                resp = self._client.retrieve_memory_records(
                    memoryId=self.memory_id,
                    namespace=namespace,
                    searchCriteria={
                        "searchQuery": query,
                        "topK": top_k,
                    },
                )
                results.extend(resp.get("memoryRecordSummaries", []))
            except ClientError as e:
                logger.warning("[LTM] retrieve_memory_records failed for ns=%s: %s", namespace, e)
        # Sort by descending relevance score
        results.sort(key=lambda r: r.get("score", 0.0), reverse=True)
        return results[:top_k]

    # ------------------------------------------------------------------
    # LLM-generated section summary
    # ------------------------------------------------------------------

    async def generate_section_summary(
        self,
        model,
        section_id: str,
        section_title: str,
        conversation_history: List[Dict],
    ) -> str:
        """
        Generate an LLM summary of the conversation for a completed section.
        Uses a lightweight strands Agent to produce 2-3 sentences.
        Falls back to a generic string on error.
        """
        try:
            from strands import Agent

            agent = Agent(
                model=model,
                system_prompt=(
                    "You are a podcast assistant. Summarize the conversation for "
                    "this section concisely in 2-3 sentences. Focus on key insights "
                    "shared by each speaker. Write plain text, no markdown."
                ),
            )

            recent_text = "\n".join(
                f"{e.get('speaker_name', 'Unknown')}: {e.get('text', '')}"
                for e in conversation_history[-10:]
                if isinstance(e, dict)
            )

            prompt = (
                f"Section '{section_title}' (id: {section_id}) just completed. "
                f"Summarize the key points discussed:\n\n{recent_text}"
            )

            result  = agent(prompt)
            summary = str(result).strip()
            logger.info("[LTM] Generated section summary for '%s': %s", section_id, summary[:120])
            return summary

        except Exception as e:
            logger.warning("[LTM] Failed to generate section summary for '%s': %s", section_id, e)
            return f"Section '{section_title}' completed."
