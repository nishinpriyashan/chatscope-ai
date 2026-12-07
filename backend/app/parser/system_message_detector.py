import re
from typing import Tuple


_SYSTEM_EXACT_PHRASES = (
    "messages and calls are end-to-end encrypted",
    "your security code with",
    "missed voice call",
    "missed video call",
    "missed group voice call",
    "missed group video call",
    "created group",
    "changed the subject",
    "changed this group's icon",
    "deleted this group's icon",
    "changed the group description",
    "deleted the group description",
    "changed the group settings",
    "turned on disappearing messages",
    "turned off disappearing messages",
    "joined using this group's invite link",
    "joined using a group link",
    "reset this group's invite link",
    "waiting for this message",
    "this chat is with a business account",
)

_SYSTEM_ACTION_RE = re.compile(
    r"\b(added|removed|left|changed their phone number|became an admin|is no longer an admin)\b",
    re.IGNORECASE,
)

_MEDIA_PATTERNS = (
    "<media omitted>",
    "media omitted",
    "image omitted",
    "video omitted",
    "audio omitted",
    "sticker omitted",
    "document omitted",
    "gif omitted",
    "contact card omitted",
)

_ATTACHED_FILE_RE = re.compile(r"(<attached:\s*[^>]+>|\(file attached\))", re.IGNORECASE)

_DELETED_PATTERNS = (
    "this message was deleted",
    "you deleted this message",
    "this message was deleted.",
)


def is_system_notification(text: str, has_sender_prefix: bool) -> bool:
    """Determine whether a message payload represents a WhatsApp system notification."""
    lowered = text.strip().lower()
    if any(phrase in lowered for phrase in _SYSTEM_EXACT_PHRASES):
        return True
    if not has_sender_prefix:
        if _SYSTEM_ACTION_RE.search(lowered):
            return True
        return True
    return False


def classify_message_type(content: str, is_system: bool) -> str:
    """Classify normalized message type ('system', 'media', 'deleted', 'call', or 'text')."""
    if is_system:
        lowered = content.strip().lower()
        if "missed voice call" in lowered or "missed video call" in lowered:
            return "call"
        return "system"

    lowered = content.strip().lower()
    if lowered in _MEDIA_PATTERNS or any(lowered == p for p in _MEDIA_PATTERNS):
        return "media"
    if _ATTACHED_FILE_RE.search(content):
        return "media"
    if lowered in _DELETED_PATTERNS:
        return "deleted"
    return "text"


def split_sender_and_body(raw_body: str) -> Tuple[str | None, str, bool]:
    """Split 'Participant: Message' into (participant, content, is_system_message)."""
    colon_idx = raw_body.find(": ")
    if colon_idx > 0:
        candidate_sender = raw_body[:colon_idx].strip()
        candidate_message = raw_body[colon_idx + 2 :]
        # Check if the candidate message itself is an embedded WhatsApp system banner
        if any(phrase in candidate_message.lower() for phrase in _SYSTEM_EXACT_PHRASES):
            return None, candidate_message, True
        if candidate_sender and len(candidate_sender) <= 100:
            return candidate_sender, candidate_message, False

    return None, raw_body.strip(), True
