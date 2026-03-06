"""
Dynamic speaker persona management for podcast orchestrator.
Speakers are discovered dynamically as they join and introduce themselves.

Aligned with KODEAI narrative (Know, Orchestrate, Design, Engineer, Accelerate):
- Shellkode = the implementer
- AWS = the platform
- Medkart CEO = business risk / operator perspective
- Medkart CTO = KODE readiness / technical acceleration
"""
import logging
from typing import Dict, Optional, List

logger = logging.getLogger("speaker_personas")

# Role templates — only the four personas from the KODEAI document
# Shellkode (implementer), AWS (platform), Medkart CEO, Medkart CTO
ROLE_TEMPLATES = {
    "Shellkode": {
        "description": "Shellkode — the implementer; how acceleration was structured and gated",
        "traits": ["Implementation-focused", "Pragmatic", "Milestone-gated rollout mindset"],
        "expertise": ["Milestone-gated rollout", "Extraction accuracy targets", "UAT", "Cost modeling", "CI/CD"],
        "question_style": "Hands-on and implementation-focused"
    },
    "AWS": {
        "description": "AWS platform expert — structural platform decisions for scale and cost predictability",
        "traits": ["Deep AWS knowledge", "Scalability focus", "Cost predictability mindset"],
        "expertise": ["Bedrock", "Textract", "Lambda", "RDS", "S3", "CloudWatch", "Serverless"],
        "question_style": "Technical and architecture-focused"
    },
    "Medkart CEO": {
        "description": "Medkart CEO — business risk and operator perspective",
        "traits": ["Customer trust focused", "Reputational risk aware", "Scaling across channels"],
        "expertise": ["Customer trust in healthcare", "Reputational exposure", "Prescription parsing", "Physical stores and digital channels"],
        "question_style": "Business-oriented; what would have broken first if acceleration was unmanaged"
    },
    "Medkart CTO": {
        "description": "Medkart CTO — KODE readiness, acceleration impact, and future AI initiatives",
        "traits": ["KODE-aligned", "Production-grade reliability focus", "Cost-per-request mindset"],
        "expertise": ["KODE readiness", "Know/Orchestrate/Design/Engineer", "Extraction accuracy", "Cost predictability", "Future AI kiosks", "Voice assistant"],
        "question_style": "Technical; readiness layers, acceleration impact, future direction"
    },
}

# Alias map: target_role_or_speaker in ROS can use these; we resolve to one of the 4 roles
ROLE_ALIASES = {
    "shellkode": "Shellkode",
    "shellkode developer": "Shellkode",
    "aws": "AWS",
    "aws expert": "AWS",
    "medkart": "Medkart CEO",
    "medkart ceo": "Medkart CEO",
    "ankur": "Medkart CEO",
    "medkart cto": "Medkart CTO",
    "varun": "Medkart CTO",
    "ceo": "Medkart CEO",
    "cto": "Medkart CTO",
    "customer": "Medkart CEO",
}

# Active participants in the current podcast session
# Key: speaker_id (assigned dynamically), Value: participant info
active_participants: Dict[str, Dict] = {}

# Counter for assigning IDs
_next_speaker_id = 1

def reset_participants():
    """Reset all participants (for new podcast session)"""
    global active_participants, _next_speaker_id
    active_participants = {}
    _next_speaker_id = 1
    logger.info("🔄 Reset all participants")

def add_participant(name: str, role: str = "Shellkode", voice_id: str = "default") -> str:
    """
    Add a new participant to the podcast

    Args:
        name: Speaker's name
        role: Their role (must be a key in ROLE_TEMPLATES)
        voice_id: Voice ID for TTS

    Returns:
        Assigned speaker_id
    """
    global _next_speaker_id

    # Validate role
    if role not in ROLE_TEMPLATES:
        logger.warning(f"⚠️ Unknown role '{role}', defaulting to 'Shellkode'")
        role = "Shellkode"

    speaker_id = str(_next_speaker_id)
    _next_speaker_id += 1

    # Get role template
    template = ROLE_TEMPLATES[role]

    # Create participant
    active_participants[speaker_id] = {
        "id": speaker_id,
        "name": name,
        "role": role,
        "voice_id": voice_id,
        "description": template["description"],
        "traits": template["traits"],
        "expertise": template["expertise"],
        "question_style": template["question_style"],
        "turn_count": 0,
        "last_turn": None
    }

    logger.info(f"✅ Added participant: {name} (ID: {speaker_id}, Role: {role})")
    return speaker_id

def get_participant(speaker_id: str) -> Optional[Dict]:
    """Get participant by ID"""
    return active_participants.get(speaker_id)

def get_all_participants() -> Dict[str, Dict]:
    """Get all active participants"""
    return active_participants.copy()

def get_participant_by_name(name: str) -> Optional[Dict]:
    """Get participant by name (case-insensitive)"""
    name_lower = name.lower()
    for participant in active_participants.values():
        if participant["name"].lower() == name_lower:
            return participant
    return None

def update_participant_role(speaker_id: str, new_role: str) -> bool:
    """Update a participant's role"""
    if speaker_id not in active_participants:
        return False
    resolved = ROLE_ALIASES.get(new_role.strip().lower(), new_role)
    if resolved not in ROLE_TEMPLATES:
        logger.warning(f"⚠️ Unknown role '{new_role}'")
        return False
    new_role = resolved

    template = ROLE_TEMPLATES[new_role]
    participant = active_participants[speaker_id]

    participant["role"] = new_role
    participant["description"] = template["description"]
    participant["traits"] = template["traits"]
    participant["expertise"] = template["expertise"]
    participant["question_style"] = template["question_style"]

    logger.info(f"✅ Updated {participant['name']}'s role to {new_role}")
    return True

def increment_turn_count(speaker_id: str, turn_number: int):
    """Increment turn count for a participant"""
    if speaker_id in active_participants:
        active_participants[speaker_id]["turn_count"] += 1
        active_participants[speaker_id]["last_turn"] = turn_number

def detect_role_from_introduction(text: str) -> str:
    """
    Detect role from introduction text.
    Organization affiliation ("from AWS", "from Shellkode", "from Medkart") is checked first
    so "Varun from AWS" → AWS, not Medkart CTO.

    Examples:
        "I am Varun from AWS" → "AWS"
        "Sagar from Shellcode" → "Shellkode"
        "I am Ankur, CEO of Medkart" → "Medkart CEO"
        "I am Varun, CTO at Medkart" → "Medkart CTO"
    """
    text_lower = text.lower()

    # 1. Organization affiliation first — "from X" drives role
    if "from aws" in text_lower or "from amazon" in text_lower or "amazon web services" in text_lower:
        return "AWS"
    if "from shellkode" in text_lower or "from shellcode" in text_lower or "implementer" in text_lower:
        return "Shellkode"
    if "from medkart" in text_lower or "from medar" in text_lower:
        if "ceo" in text_lower or "ankur" in text_lower:
            return "Medkart CEO"
        if "cto" in text_lower or "varun" in text_lower:
            return "Medkart CTO"
        return "Medkart CEO"  # default for "from Medkart"

    # 2. Name-only / keyword-based (no "from Organization")
    if any(k in text_lower for k in ["ankur", "medkart ceo"]) or (
        "medkart" in text_lower and "ceo" in text_lower
    ):
        return "Medkart CEO"
    if any(k in text_lower for k in ["varun", "medkart cto"]) or (
        "medkart" in text_lower and "cto" in text_lower
    ):
        return "Medkart CTO"
    if any(k in text_lower for k in ["aws", "cloud architect", "platform"]):
        return "AWS"
    if any(k in text_lower for k in ["shellkode", "shellcode"]):
        return "Shellkode"
    if any(k in text_lower for k in ["developer", "engineer", "programmer", "coder", "tech", "host", "moderator"]):
        return "Shellkode"
    if any(k in text_lower for k in ["business", "client", "customer", "stakeholder", "manager", "product owner", "medkart"]):
        return "Medkart CEO"

    return "Shellkode"


def role_matches_target(participant_role: str, target: str) -> bool:
    """
    Check if a participant's role matches the ROS target_role_or_speaker.
    Handles aliases: Shellkode/ShellKode Developer, AWS/AWS Expert, Customer→Medkart CEO.
    """
    if not target or not participant_role:
        return False
    t = target.strip().lower()
    pr = participant_role.strip().lower()
    if t == pr:
        return True
    resolved = ROLE_ALIASES.get(t)
    if resolved and resolved.lower() == pr:
        return True
    equivalents = {
        "shellkode": ["shellkode", "shellkode developer"],
        "aws": ["aws", "aws expert"],
        "medkart ceo": ["medkart ceo", "customer"],
        "medkart cto": ["medkart cto"],
    }
    allowed = equivalents.get(pr, [pr])
    return t in allowed or pr in equivalents.get(t, [t])

def get_speaker_name(speaker_id: str) -> str:
    """Get speaker name by ID"""
    participant = get_participant(speaker_id)
    if participant:
        return participant["name"]
    return f"Speaker {speaker_id}"

def get_speaker_role(speaker_id: str) -> str:
    """Get speaker role by ID"""
    participant = get_participant(speaker_id)
    if participant:
        return participant["role"]
    return "Shellkode"

# Backward compatibility aliases
def get_persona(speaker_id: str) -> Dict:
    """Get participant (backward compatibility)"""
    participant = get_participant(speaker_id)
    if participant:
        return participant
    # Return empty participant for unknown IDs
    return {
        "id": speaker_id,
        "name": f"Unknown {speaker_id}",
        "role": "Shellkode",
        "traits": [],
        "expertise": []
    }

def set_speaker_name(speaker_id: str, name: str):
    """Set speaker name (backward compatibility)"""
    if speaker_id in active_participants:
        active_participants[speaker_id]["name"] = name
        logger.info(f"✅ Updated speaker {speaker_id} name to {name}")
        return True
    return False
