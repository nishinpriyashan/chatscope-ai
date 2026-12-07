from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ALL_PDF_SECTIONS = [
    "cover_page",
    "conversation_overview",
    "general_statistics",
    "participant_comparison",
    "activity_charts",
    "sentiment_analysis",
    "emoji_analysis",
    "response_time_analysis",
    "ai_summary",
    "methodology_and_limitations",
]


def _make_table(rows: List[List[Any]], col_widths: Optional[List[float]] = None) -> Table:
    table = Table(rows, colWidths=col_widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#10182B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#F8FAFC")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def _render_hourly_chart_buf(hourly: List[Dict[str, Any]]) -> BytesIO:
    hours = [h["hour"] for h in hourly]
    counts = [h["count"] for h in hourly]

    fig, ax = plt.subplots(figsize=(6.5, 2.6), dpi=150)
    ax.bar(hours, counts, color="#7C5CFC", width=0.75)
    ax.set_title("Hourly Message Activity (0–23h)", fontsize=10, fontweight="bold")
    ax.set_xlabel("Hour of Day", fontsize=8)
    ax.set_ylabel("Messages", fontsize=8)
    ax.set_xticks(range(0, 24, 2))
    ax.tick_params(labelsize=7)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    fig.tight_layout()

    buf = BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return buf


def _render_sentiment_chart_buf(distribution: List[Dict[str, Any]]) -> BytesIO:
    labels = [d["sentiment"] for d in distribution]
    counts = [d["count"] for d in distribution]
    palette = ["#22C55E", "#21B8FF", "#EF4444"]

    fig, ax = plt.subplots(figsize=(5.5, 2.4), dpi=150)
    ax.bar(labels, counts, color=palette[: len(labels)], width=0.5)
    ax.set_title("Sentiment Distribution (VADER Estimate)", fontsize=10, fontweight="bold")
    ax.set_ylabel("Messages", fontsize=8)
    ax.tick_params(labelsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    fig.tight_layout()

    buf = BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return buf


def _safe_text(val: Any) -> str:
    return str(val if val is not None else "—").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def generate_pdf_report(
    output_path: Path,
    conversation: Dict[str, Any],
    overview: Dict[str, Any],
    participants: Dict[str, Any],
    activity: Dict[str, Any],
    sentiment: Dict[str, Any],
    emojis: Dict[str, Any],
    response_times: Dict[str, Any],
    insights: Dict[str, Any],
    sections: Optional[List[str]] = None,
) -> Path:
    """Generate a customizable multi-section PDF analytics report using ReportLab."""
    selected = set(sections if sections else ALL_PDF_SECTIONS)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=24,
        textColor=colors.HexColor("#10182B"),
        spaceAfter=10,
    )
    h2_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#4C1D95"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyCopy",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#1E293B"),
    )

    story: List[Any] = []
    generated_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    if "cover_page" in selected:
        story.append(Spacer(1, 1.2 * inch))
        story.append(Paragraph("ChatScope AI", title_style))
        story.append(Paragraph("Intelligent WhatsApp Conversation Analytics Report", styles["Heading2"]))
        story.append(Spacer(1, 0.3 * inch))
        story.append(
            _make_table(
                [
                    ["Report Attribute", "Details"],
                    ["Conversation Title", _safe_text(conversation.get("title"))],
                    ["Source Filename", _safe_text(conversation.get("original_filename"))],
                    ["Detected Format", _safe_text(conversation.get("detected_format"))],
                    ["Encoding", _safe_text(conversation.get("encoding"))],
                    ["Date Span", f"{_safe_text(overview.get('first_message_date'))} to {_safe_text(overview.get('last_message_date'))}"],
                    ["Generated On", generated_str],
                ],
                col_widths=[2.1 * inch, 4.4 * inch],
            )
        )
        story.append(Spacer(1, 0.4 * inch))
        story.append(
            Paragraph(
                "Privacy Notice: This report was generated locally from user-uploaded conversation data.",
                body_style,
            )
        )
        story.append(PageBreak())

    if "conversation_overview" in selected:
        story.append(Paragraph("1. Conversation Overview", h2_style))
        story.append(
            Paragraph(
                f"Conversation <b>{_safe_text(conversation.get('title'))}</b> contains "
                f"<b>{overview.get('total_messages', 0)}</b> total records across "
                f"<b>{overview.get('total_participants', 0)}</b> active participants over a span of "
                f"<b>{_safe_text(overview.get('conversation_duration'))}</b>.",
                body_style,
            )
        )
        story.append(Spacer(1, 8))

    if "general_statistics" in selected:
        story.append(Paragraph("2. General Statistics", h2_style))
        story.append(
            _make_table(
                [
                    ["Metric", "Value", "Metric", "Value"],
                    ["Total Messages", overview.get("total_messages", 0), "Total Words", overview.get("total_words", 0)],
                    ["User Messages", overview.get("user_messages", 0), "Total Characters", overview.get("total_characters", 0)],
                    ["System Messages", overview.get("system_messages", 0), "Avg Words / Msg", overview.get("average_words_per_message", 0)],
                    ["Media Placeholders", overview.get("media_messages", 0), "Messages / Day", overview.get("messages_per_day", 0)],
                ],
                col_widths=[1.6 * inch, 1.65 * inch, 1.6 * inch, 1.65 * inch],
            )
        )
        story.append(Spacer(1, 10))

    if "participant_comparison" in selected:
        story.append(Paragraph("3. Participant Comparison", h2_style))
        p_rows = [["Participant", "Messages", "Share (%)", "Words", "Questions", "Initiations"]]
        for p in participants.get("participants", [])[:15]:
            p_rows.append(
                [
                    _safe_text(p.get("participant")),
                    p.get("total_messages", 0),
                    f"{p.get('percentage_of_messages', 0)}%",
                    p.get("total_words", 0),
                    p.get("question_count", 0),
                    p.get("conversations_started", 0),
                ]
            )
        story.append(_make_table(p_rows, col_widths=[2.0 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch]))
        story.append(Spacer(1, 10))

    if "activity_charts" in selected and activity.get("hourly"):
        story.append(Paragraph("4. Message Activity Charts", h2_style))
        hourly_buf = _render_hourly_chart_buf(activity["hourly"])
        story.append(Image(hourly_buf, width=6.2 * inch, height=2.5 * inch))
        story.append(Spacer(1, 10))

    if "sentiment_analysis" in selected:
        story.append(Paragraph("5. Sentiment Analysis", h2_style))
        dist = sentiment.get("distribution", [])
        if dist:
            s_rows = [["Sentiment Class", "Count", "Percentage"]]
            for d in dist:
                s_rows.append([d["sentiment"], d["count"], f"{d['percentage']}%"])
            story.append(_make_table(s_rows, col_widths=[2.4 * inch, 2.0 * inch, 2.1 * inch]))
            story.append(Spacer(1, 8))
            sent_buf = _render_sentiment_chart_buf(dist)
            story.append(Image(sent_buf, width=5.4 * inch, height=2.3 * inch))
            story.append(Spacer(1, 10))

    if "emoji_analysis" in selected:
        story.append(Paragraph("6. Emoji Analysis", h2_style))
        story.append(
            Paragraph(
                f"Total emojis detected: <b>{emojis.get('total_emojis', 0)}</b> "
                f"(Unique: <b>{emojis.get('unique_emojis', 0)}</b>).",
                body_style,
            )
        )
        top_em = emojis.get("top_emojis", [])[:10]
        if top_em:
            em_rows = [["Rank", "Unicode Codepoint(s)", "Count"]]
            for idx, item in enumerate(top_em, start=1):
                codepoints = " ".join(f"U+{ord(ch):X}" for ch in str(item["emoji"]))
                em_rows.append([idx, codepoints, item["count"]])
            story.append(Spacer(1, 6))
            story.append(_make_table(em_rows, col_widths=[1.0 * inch, 3.5 * inch, 2.0 * inch]))
        story.append(Spacer(1, 10))

    if "response_time_analysis" in selected:
        story.append(Paragraph("7. Response Time Analysis", h2_style))
        rt_rows = [["Participant", "Replies", "Avg (s)", "Median (s)", "Response Rate"]]
        for r in response_times.get("comparison", [])[:15]:
            rt_rows.append(
                [
                    _safe_text(r.get("participant")),
                    r.get("reply_count", 0),
                    _safe_text(r.get("average_response_seconds")),
                    _safe_text(r.get("median_response_seconds")),
                    f"{r.get('response_rate_percent', 0)}%",
                ]
            )
        story.append(_make_table(rt_rows, col_widths=[2.1 * inch, 1.0 * inch, 1.1 * inch, 1.1 * inch, 1.2 * inch]))
        story.append(Spacer(1, 10))

    if "ai_summary" in selected:
        story.append(Paragraph("8. AI-Generated & Metric-Grounded Summary", h2_style))
        story.append(
            Paragraph(
                f"<i>{_safe_text(insights.get('ai_generated_label'))}</i>",
                body_style,
            )
        )
        story.append(Spacer(1, 4))
        story.append(Paragraph(_safe_text(insights.get("summary")), body_style))
        topics = insights.get("topics", [])[:8]
        if topics:
            topic_str = ", ".join(f"{_safe_text(t['topic'])} ({t['score']})" for t in topics)
            story.append(Spacer(1, 6))
            story.append(Paragraph(f"<b>Top Extracted Topics:</b> {topic_str}", body_style))
        story.append(Spacer(1, 10))

    if "methodology_and_limitations" in selected:
        story.append(Paragraph("9. Methodology and Limitations", h2_style))
        notes = [
            _safe_text(response_times.get("methodology")),
            _safe_text(sentiment.get("limitations_notice")),
            _safe_text(insights.get("data_minimization_note")),
        ]
        for note in notes:
            if note and note != "—":
                story.append(Paragraph(f"• {note}", body_style))
                story.append(Spacer(1, 4))

    doc.build(story)
    return output_path
