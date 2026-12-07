from dataclasses import dataclass, field
from datetime import datetime
import re
from typing import List, Optional, Pattern, Tuple


@dataclass(frozen=True)
class FormatPattern:
    """Named WhatsApp message header pattern."""

    name: str
    regex: Pattern[str]


FORMAT_PATTERNS: Tuple[FormatPattern, ...] = (
    FormatPattern(
        name="ios_bracketed",
        regex=re.compile(
            r"^\[(?P<date>\d{1,4}[\/\.\-]\d{1,2}[\/\.\-]\d{1,4}),?\s+"
            r"(?P<time>\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AaPp]\.?[Mm]\.?)?)\]\s+(?P<body>.+)$"
        ),
    ),
    FormatPattern(
        name="android_dash",
        regex=re.compile(
            r"^(?P<date>\d{1,4}[\/\.\-]\d{1,2}[\/\.\-]\d{1,4}),?\s+"
            r"(?P<time>\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AaPp]\.?[Mm]\.?)?)\s+[-–—]\s+(?P<body>.+)$"
        ),
    ),
    FormatPattern(
        name="space_separated",
        regex=re.compile(
            r"^(?P<date>\d{4}-\d{2}-\d{2}|\d{1,2}[\/\.]\d{1,2}[\/\.]\d{2,4}),?\s+"
            r"(?P<time>\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AaPp]\.?[Mm]\.?)?)\s+(?P<body>.+)$"
        ),
    ),
)

_DATE_SPLIT_RE = re.compile(r"[\/\.\-]")
_TIME_PARSE_RE = re.compile(
    r"^\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([AaPp]\.?[Mm]\.?)?\s*$"
)


@dataclass
class FormatDetectionResult:
    """Summary of detected WhatsApp export format, date order, and confidence."""

    format_name: str
    pattern: Optional[FormatPattern]
    date_order: str  # "dmy" | "mdy" | "ymd"
    date_order_ambiguous: bool
    uses_12h_clock: bool
    confidence: float
    requires_confirmation: bool
    matched_header_lines: int
    total_non_empty_lines: int
    warnings: List[str] = field(default_factory=list)


def _infer_date_order(
    date_strings: List[str], preferred_date_order: str = "auto"
) -> Tuple[str, bool]:
    """Infer DMY vs MDY vs YMD from observed numeric date components."""
    normalized_pref = (preferred_date_order or "auto").lower()
    if normalized_pref in {"dmy", "mdy", "ymd"}:
        return normalized_pref, False

    ymd_hits = 0
    dmy_evidence = 0
    mdy_evidence = 0

    for raw in date_strings:
        parts = _DATE_SPLIT_RE.split(raw.strip())
        if len(parts) != 3:
            continue
        if len(parts[0]) == 4:
            ymd_hits += 1
            continue
        try:
            first, second = int(parts[0]), int(parts[1])
        except ValueError:
            continue
        if first > 12:
            dmy_evidence += 1
        if second > 12:
            mdy_evidence += 1

    if ymd_hits > 0 and ymd_hits >= len(date_strings) * 0.5:
        return "ymd", False
    if dmy_evidence > 0 and mdy_evidence == 0:
        return "dmy", False
    if mdy_evidence > 0 and dmy_evidence == 0:
        return "mdy", False
    if dmy_evidence > mdy_evidence:
        return "dmy", True
    if mdy_evidence > dmy_evidence:
        return "mdy", True

    # Neither day nor month exceeded 12 across the entire file; default DMY (most common globally)
    return "dmy", True


def parse_whatsapp_datetime(
    date_str: str, time_str: str, date_order: str
) -> Optional[datetime]:
    """Parse date and time strings into a Python datetime using the resolved date order."""
    parts = _DATE_SPLIT_RE.split(date_str.strip())
    if len(parts) != 3:
        return None

    try:
        if date_order == "ymd" or len(parts[0]) == 4:
            year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
        elif date_order == "mdy":
            month, day, year = int(parts[0]), int(parts[1]), int(parts[2])
        else:
            day, month, year = int(parts[0]), int(parts[1]), int(parts[2])
    except ValueError:
        return None

    if year < 100:
        year += 2000

    time_match = _TIME_PARSE_RE.match(time_str)
    if not time_match:
        return None

    hour = int(time_match.group(1))
    minute = int(time_match.group(2))
    second = int(time_match.group(3)) if time_match.group(3) else 0
    ampm = time_match.group(4)

    if ampm:
        meridiem = ampm.replace(".", "").upper()
        if hour < 1 or hour > 12:
            return None
        if meridiem == "PM" and hour != 12:
            hour += 12
        elif meridiem == "AM" and hour == 12:
            hour = 0
    elif hour > 23:
        return None

    if minute > 59 or second > 59:
        return None

    try:
        return datetime(year, month, day, hour, minute, second)
    except ValueError:
        return None


def detect_format(
    lines: List[str], preferred_date_order: str = "auto"
) -> FormatDetectionResult:
    """Inspect lines of a WhatsApp export to detect header format, date order, and confidence."""
    non_empty = [line for line in lines if line.strip()]
    total_non_empty = len(non_empty)
    warnings: List[str] = []

    if total_non_empty == 0:
        return FormatDetectionResult(
            format_name="empty",
            pattern=None,
            date_order="dmy",
            date_order_ambiguous=False,
            uses_12h_clock=False,
            confidence=0.0,
            requires_confirmation=True,
            matched_header_lines=0,
            total_non_empty_lines=0,
            warnings=["No non-empty lines were found in the uploaded file."],
        )

    sample_lines = lines[:2000]
    sample_non_empty = sum(1 for line in sample_lines if line.strip())

    best_pattern: Optional[FormatPattern] = None
    best_matches: List[Tuple[int, re.Match[str]]] = []

    for pattern in FORMAT_PATTERNS:
        matches: List[Tuple[int, re.Match[str]]] = []
        for idx, line in enumerate(sample_lines):
            m = pattern.regex.match(line.strip())
            if m:
                matches.append((idx, m))
        if len(matches) > len(best_matches):
            best_matches = matches
            best_pattern = pattern

    if not best_pattern and len(lines) > len(sample_lines):
        sample_lines = lines
        sample_non_empty = total_non_empty
        for pattern in FORMAT_PATTERNS:
            matches = []
            for idx, line in enumerate(sample_lines):
                m = pattern.regex.match(line.strip())
                if m:
                    matches.append((idx, m))
            if len(matches) > len(best_matches):
                best_matches = matches
                best_pattern = pattern

    if not best_pattern or len(best_matches) == 0:
        warnings.append(
            "No standard WhatsApp timestamp headers detected. Falling back to timestamp-less line parsing."
        )
        return FormatDetectionResult(
            format_name="unstructured_no_timestamps",
            pattern=None,
            date_order="dmy",
            date_order_ambiguous=False,
            uses_12h_clock=False,
            confidence=0.25,
            requires_confirmation=True,
            matched_header_lines=0,
            total_non_empty_lines=total_non_empty,
            warnings=warnings,
        )

    date_strings = [m.group("date") for _, m in best_matches]
    time_strings = [m.group("time") for _, m in best_matches]
    date_order, ambiguous = _infer_date_order(date_strings, preferred_date_order)
    uses_12h = any("AM" in t.upper() or "PM" in t.upper() or "A.M" in t.upper() or "P.M" in t.upper() for t in time_strings)

    valid_timestamps = sum(
        1
        for _, m in best_matches
        if parse_whatsapp_datetime(m.group("date"), m.group("time"), date_order) is not None
    )
    timestamp_validity_ratio = valid_timestamps / len(best_matches)

    first_match_idx = best_matches[0][0]
    orphan_prefix_lines = sum(1 for line in sample_lines[:first_match_idx] if line.strip())
    denom = max(1, sample_non_empty)
    coverage_ratio = max(0.0, (denom - orphan_prefix_lines) / denom)

    confidence = round(min(1.0, (timestamp_validity_ratio * 0.75) + (coverage_ratio * 0.25)), 3)

    if ambiguous and preferred_date_order == "auto":
        warnings.append(
            "Date order (DD/MM vs MM/DD) could not be uniquely proven because all day/month values are <= 12; defaulted to DMY."
        )
    if timestamp_validity_ratio < 0.85:
        warnings.append(
            f"Some matched timestamps ({len(best_matches) - valid_timestamps}) could not be parsed cleanly."
        )
    if orphan_prefix_lines > 3:
        warnings.append(
            f"Found {orphan_prefix_lines} unstructured lines before the first recognized timestamp header."
        )

    requires_confirmation = confidence < 0.70 or valid_timestamps == 0

    return FormatDetectionResult(
        format_name=best_pattern.name,
        pattern=best_pattern,
        date_order=date_order,
        date_order_ambiguous=ambiguous,
        uses_12h_clock=uses_12h,
        confidence=confidence,
        requires_confirmation=requires_confirmation,
        matched_header_lines=len(best_matches),
        total_non_empty_lines=total_non_empty,
        warnings=warnings,
    )
