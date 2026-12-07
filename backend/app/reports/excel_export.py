from pathlib import Path
from typing import Any, Dict, List

from openpyxl.styles import Font, PatternFill
import pandas as pd


def export_conversation_excel(
    output_path: Path,
    conversation_title: str,
    overview: Dict[str, Any],
    participants: Dict[str, Any],
    categories: Dict[str, Any],
    sentiment: Dict[str, Any],
    response_times: Dict[str, Any],
    insights: Dict[str, Any],
    messages: List[Dict[str, Any]],
) -> Path:
    """Export multi-sheet Excel (.xlsx) workbook containing summary, participants, NLP, and messages."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    overview_rows = [
        {"Metric": "Conversation Title", "Value": conversation_title},
        {"Metric": "Total Messages", "Value": overview.get("total_messages", 0)},
        {"Metric": "User Messages", "Value": overview.get("user_messages", 0)},
        {"Metric": "System Messages", "Value": overview.get("system_messages", 0)},
        {"Metric": "Media Placeholders", "Value": overview.get("media_messages", 0)},
        {"Metric": "Total Participants", "Value": overview.get("total_participants", 0)},
        {"Metric": "Total Words", "Value": overview.get("total_words", 0)},
        {"Metric": "Total Characters", "Value": overview.get("total_characters", 0)},
        {"Metric": "Average Words / Message", "Value": overview.get("average_words_per_message", 0)},
        {"Metric": "First Message Date", "Value": overview.get("first_message_date") or "N/A"},
        {"Metric": "Last Message Date", "Value": overview.get("last_message_date") or "N/A"},
        {"Metric": "Conversation Duration", "Value": overview.get("conversation_duration") or "N/A"},
        {"Metric": "Messages / Day", "Value": overview.get("messages_per_day", 0)},
        {"Metric": "Avg Response Time (s)", "Value": response_times.get("average_response_seconds") or "N/A"},
        {"Metric": "Summary", "Value": insights.get("summary") or ""},
    ]

    participant_rows = [
        {
            "Participant": p.get("participant"),
            "Total Messages": p.get("total_messages"),
            "Share (%)": p.get("percentage_of_messages"),
            "Total Words": p.get("total_words"),
            "Avg Message Length": p.get("average_message_length"),
            "Questions": p.get("question_count"),
            "Emojis": p.get("emoji_count"),
            "Media Count": p.get("media_count"),
            "Conversations Started": p.get("conversations_started"),
            "Avg Response (s)": p.get("average_response_seconds"),
            "Response Rate (%)": p.get("response_rate_percent"),
        }
        for p in participants.get("participants", [])
    ]

    category_rows = [
        {
            "Category": c.get("category"),
            "Count": c.get("count"),
            "Share of Text Messages (%)": c.get("percentage_of_text_messages"),
        }
        for c in categories.get("categories", [])
    ]

    sentiment_rows = [
        {
            "Sentiment": s.get("sentiment"),
            "Count": s.get("count"),
            "Percentage (%)": s.get("percentage"),
        }
        for s in sentiment.get("distribution", [])
    ]

    message_rows = [
        {
            "Timestamp": (
                m["timestamp_dt"].replace(tzinfo=None).isoformat()
                if m.get("timestamp_dt")
                else ""
            ),
            "Participant": m.get("participant") or "System",
            "Type": m.get("message_type"),
            "Word Count": m.get("word_count", 0),
            "Category": m.get("category") or "",
            "Sentiment": m.get("sentiment") or "",
            "Emotion": m.get("emotion") or "",
            "Content": m.get("message") or "",
        }
        for m in messages
    ]

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        pd.DataFrame(overview_rows).to_excel(writer, sheet_name="Overview", index=False)
        pd.DataFrame(participant_rows).to_excel(writer, sheet_name="Participants", index=False)
        pd.DataFrame(category_rows).to_excel(writer, sheet_name="Categories", index=False)
        pd.DataFrame(sentiment_rows).to_excel(writer, sheet_name="Sentiment", index=False)
        pd.DataFrame(message_rows).to_excel(writer, sheet_name="Messages", index=False)

        header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        header_font = Font(color="F8FAFC", bold=True)
        for ws in writer.book.worksheets:
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
            ws.freeze_panes = "A2"

    return output_path
