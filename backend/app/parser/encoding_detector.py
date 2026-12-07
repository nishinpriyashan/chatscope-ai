from dataclasses import dataclass
import re
from typing import Tuple


SUPPORTED_BOMS: Tuple[Tuple[bytes, str], ...] = (
    (b"\xef\xbb\xbf", "utf-8-sig"),
    (b"\xff\xfe", "utf-16-le"),
    (b"\xfe\xff", "utf-16-be"),
)

# Invisible directional & narrow space characters frequently injected by iOS/Android WhatsApp exports
_INVISIBLE_CHARS_RE = re.compile(r"[\u200e\u200f\u202a-\u202e\ufeff]")
_SPECIAL_SPACES_RE = re.compile(r"[\u202f\u00a0]")


@dataclass(frozen=True)
class EncodingDetectionResult:
    """Result of decoding raw uploaded bytes into clean normalized text."""

    text: str
    encoding: str
    bom_detected: bool


def _looks_like_utf16_without_bom(raw_bytes: bytes) -> str | None:
    """Heuristically detect UTF-16LE/BE when BOM is missing."""
    sample = raw_bytes[:4096]
    if len(sample) < 4 or len(sample) % 2 != 0:
        return None
    even_nulls = sum(1 for i in range(0, len(sample), 2) if sample[i] == 0)
    odd_nulls = sum(1 for i in range(1, len(sample), 2) if sample[i] == 0)
    half = len(sample) // 2
    if odd_nulls > half * 0.3 and even_nulls < half * 0.05:
        return "utf-16-le"
    if even_nulls > half * 0.3 and odd_nulls < half * 0.05:
        return "utf-16-be"
    return None


def _validate_plain_text(decoded: str) -> None:
    """Reject binary payloads masquerading as .txt files."""
    if "\x00" in decoded:
        raise ValueError("Uploaded file contains binary null bytes and is not valid plain text.")
    sample = decoded[:4096]
    if not sample:
        return
    control_chars = sum(
        1 for ch in sample if ord(ch) < 32 and ch not in ("\n", "\r", "\t")
    )
    if control_chars / len(sample) > 0.05:
        raise ValueError("Uploaded file contains excessive binary control characters.")


def _normalize_text(text: str) -> str:
    """Normalize line endings and strip invisible WhatsApp directional markers."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _INVISIBLE_CHARS_RE.sub("", text)
    text = _SPECIAL_SPACES_RE.sub(" ", text)
    return text


def detect_and_decode(raw_bytes: bytes) -> EncodingDetectionResult:
    """Detect text encoding (UTF-8, UTF-16, or fallback) and return clean normalized text."""
    if not raw_bytes or not raw_bytes.strip():
        raise ValueError("Uploaded file is empty.")

    for bom, enc_name in SUPPORTED_BOMS:
        if raw_bytes.startswith(bom):
            stripped = raw_bytes[len(bom) :]
            try:
                decoded = stripped.decode(enc_name if enc_name != "utf-8-sig" else "utf-8")
                _validate_plain_text(decoded)
                return EncodingDetectionResult(
                    text=_normalize_text(decoded),
                    encoding=enc_name,
                    bom_detected=True,
                )
            except UnicodeDecodeError as exc:
                raise ValueError(f"Failed to decode file using detected {enc_name} BOM.") from exc

    utf16_guess = _looks_like_utf16_without_bom(raw_bytes)
    candidate_encodings = (
        [utf16_guess, "utf-8", "cp1252", "latin-1"]
        if utf16_guess
        else ["utf-8", "cp1252", "latin-1"]
    )

    for enc in candidate_encodings:
        if not enc:
            continue
        try:
            decoded = raw_bytes.decode(enc)
            _validate_plain_text(decoded)
            return EncodingDetectionResult(
                text=_normalize_text(decoded),
                encoding=enc,
                bom_detected=False,
            )
        except (UnicodeDecodeError, ValueError):
            continue

    raise ValueError("Unable to decode file as UTF-8, UTF-16, or plain text.")
