from dataclasses import dataclass
from typing import Dict, List


@dataclass
class ExtractedParticipant:
    """Aggregated summary for a unique conversation participant."""

    display_name: str
    total_messages: int = 0
    total_words: int = 0
    media_count: int = 0


def extract_participants(messages: List[dict]) -> List[ExtractedParticipant]:
    """Extract unique non-system participants and aggregate message/word counts."""
    registry: Dict[str, ExtractedParticipant] = {}

    for msg in messages:
        if msg.get("is_system_message"):
            continue
        participant_name = msg.get("participant")
        if not participant_name:
            continue

        if participant_name not in registry:
            registry[participant_name] = ExtractedParticipant(display_name=participant_name)

        entry = registry[participant_name]
        entry.total_messages += 1
        entry.total_words += int(msg.get("word_count", 0))
        if msg.get("message_type") == "media":
            entry.media_count += 1

    return sorted(registry.values(), key=lambda p: p.total_messages, reverse=True)
