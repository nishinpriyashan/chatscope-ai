from pathlib import Path

import pytest

from app.parser.encoding_detector import detect_and_decode
from app.parser.format_detector import detect_format, parse_whatsapp_datetime
from app.parser.message_normalizer import parse_whatsapp_bytes


SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample-data"


def test_encoding_detector_utf8_utf16_and_markers() -> None:
    sample = "\u200e[12/03/2026, 10:30\u202fAM] John: Hello 🌍"
    for enc in ("utf-8", "utf-8-sig", "utf-16-le", "utf-16-be"):
        raw = sample.encode(enc)
        if enc == "utf-16-le":
            raw = b"\xff\xfe" + raw
        elif enc == "utf-16-be":
            raw = b"\xfe\xff" + raw
        result = detect_and_decode(raw)
        assert "\u200e" not in result.text
        assert "[12/03/2026, 10:30 AM] John: Hello 🌍" in result.text


def test_encoding_detector_rejects_binary_and_empty() -> None:
    with pytest.raises(ValueError):
        detect_and_decode(b"")
    with pytest.raises(ValueError):
        detect_and_decode(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")


def test_format_detector_dmy_vs_mdy_and_dot_separator() -> None:
    dmy_lines = [
        "18.03.2026, 09:15 - Alex: Morning!",
        "19.03.2026, 09:20 - Maya: Hi there",
    ]
    res_dmy = detect_format(dmy_lines)
    assert res_dmy.format_name == "android_dash"
    assert res_dmy.date_order == "dmy"
    assert res_dmy.confidence >= 0.85

    mdy_lines = [
        "[03/25/2026, 9:15 PM] Alex: Hey",
        "[03/26/2026, 9:20 PM] Maya: Hello",
    ]
    res_mdy = detect_format(mdy_lines)
    assert res_mdy.format_name == "ios_bracketed"
    assert res_mdy.date_order == "mdy"
    assert res_mdy.uses_12h_clock is True

    dt = parse_whatsapp_datetime("03/25/2026", "9:15 PM", "mdy")
    assert dt is not None
    assert dt.month == 3 and dt.day == 25 and dt.hour == 21


def test_format_detector_without_timestamps_requires_confirmation() -> None:
    lines = ["John: Hey there", "Sarah: Doing well, thanks!"]
    res = detect_format(lines)
    assert res.format_name == "unstructured_no_timestamps"
    assert res.requires_confirmation is True
    assert res.confidence < 0.70

    parsed = parse_whatsapp_bytes("\n".join(lines).encode("utf-8"))
    assert len(parsed.messages) == 2
    assert parsed.participants[0].display_name in {"John", "Sarah"}


def test_parse_sample_1on1_android_fixture() -> None:
    raw = (SAMPLE_DIR / "sample_1on1_android.txt").read_bytes()
    parsed = parse_whatsapp_bytes(raw)
    assert parsed.format_info.format_name == "android_dash"
    assert parsed.format_info.requires_confirmation is False
    assert len(parsed.participants) == 2
    names = {p.display_name for p in parsed.participants}
    assert names == {"Alex Carter", "Maya Silva"}
    assert parsed.system_message_count == 1
    assert parsed.media_message_count == 1

    # Check multiline message preservation
    multiline_msgs = [m for m in parsed.messages if "\n" in m["message"]]
    assert len(multiline_msgs) == 1
    assert "section 3" in multiline_msgs[0]["message"]

    # Check canonical normalized schema keys
    first = parsed.messages[0]
    for key in (
        "id",
        "conversation_id",
        "participant",
        "timestamp",
        "message",
        "message_type",
        "is_system_message",
        "word_count",
        "character_count",
    ):
        assert key in first


def test_parse_sample_group_ios_and_multilingual_fixtures() -> None:
    group_raw = (SAMPLE_DIR / "sample_group_ios.txt").read_bytes()
    group_parsed = parse_whatsapp_bytes(group_raw)
    assert group_parsed.format_info.format_name == "ios_bracketed"
    assert group_parsed.system_message_count == 2  # encryption banner + added Dilshan
    assert group_parsed.media_message_count == 1  # image omitted
    assert {p.display_name for p in group_parsed.participants} == {
        "Kasun Perera",
        "Nimali Fernando",
        "Dr. Rohan Jayawardena",
        "Dilshan Silva",
    }

    multi_raw = (SAMPLE_DIR / "sample_multilingual_singlish.txt").read_bytes()
    multi_parsed = parse_whatsapp_bytes(multi_raw)
    assert any("සුභ සැන්දෑවක්" in m["message"] for m in multi_parsed.messages)
    assert any("😄" in m["message"] for m in multi_parsed.messages)
