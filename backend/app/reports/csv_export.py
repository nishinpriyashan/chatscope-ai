from pathlib import Path
from typing import Any, Dict, List

import pandas as pd


def export_conversation_csv(
    output_path: Path,
    messages: List[Dict[str, Any]],
) -> Path:
    """Export normalized messages and NLP annotations to a UTF-8-BOM CSV file."""
    rows = [
        {
            "message_id": m.get("id"),
            "timestamp": m["timestamp_dt"].isoformat() if m.get("timestamp_dt") else "",
            "participant": m.get("participant") or "System",
            "message_type": m.get("message_type"),
            "is_system_message": m.get("is_system_message"),
            "word_count": m.get("word_count", 0),
            "character_count": m.get("character_count", 0),
            "category": m.get("category") or "",
            "sentiment": m.get("sentiment") or "",
            "emotion": m.get("emotion") or "",
            "content": m.get("message") or "",
        }
        for m in messages
    ]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")
    return output_path
