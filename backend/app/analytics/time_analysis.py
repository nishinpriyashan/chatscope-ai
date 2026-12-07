from collections import Counter
from datetime import datetime
from typing import Any, Dict, List

import pandas as pd


WEEKDAY_ORDER = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


def _classify_day_period(hour: int) -> str:
    if 5 <= hour <= 11:
        return "Morning"
    if 12 <= hour <= 16:
        return "Afternoon"
    if 17 <= hour <= 20:
        return "Evening"
    return "Night"


def compute_time_analysis(
    messages: List[Dict[str, Any]],
    inactivity_gap_hours: float = 24.0,
) -> Dict[str, Any]:
    """Compute hourly, daily, weekly, monthly, yearly, weekday/weekend, and gap analytics."""
    timestamped: List[Dict[str, Any]] = [
        m for m in messages
        if not m.get("is_system_message") and m.get("timestamp_dt") is not None
    ]

    if not timestamped:
        return {
            "timestamped_message_count": 0,
            "hourly": [{"hour": h, "count": 0} for h in range(24)],
            "daily": [],
            "weekly": [{"day": d, "count": 0} for d in WEEKDAY_ORDER],
            "heatmap": [],
            "monthly": [],
            "yearly": [],
            "weekday_vs_weekend": {
                "weekday": 0,
                "weekend": 0,
                "weekday_percent": 0.0,
                "weekend_percent": 0.0,
            },
            "day_periods": [
                {"period": p, "count": 0}
                for p in ("Morning", "Afternoon", "Evening", "Night")
            ],
            "most_active_dates": [],
            "inactive_periods": [],
            "note": "No timestamps were detected in this conversation.",
        }

    timestamps: List[datetime] = sorted(m["timestamp_dt"] for m in timestamped)
    df = pd.DataFrame({"ts": pd.to_datetime(timestamps)})
    df["hour"] = df["ts"].dt.hour
    df["date"] = df["ts"].dt.strftime("%Y-%m-%d")
    df["day_name"] = df["ts"].dt.day_name()
    df["month"] = df["ts"].dt.strftime("%Y-%m")
    df["year"] = df["ts"].dt.strftime("%Y")
    df["is_weekend"] = df["ts"].dt.day_of_week >= 5

    hour_counts = df["hour"].value_counts().to_dict()
    hourly = [{"hour": h, "count": int(hour_counts.get(h, 0))} for h in range(24)]

    daily_series = df.groupby("date").size().sort_index()
    daily = [{"date": str(d), "count": int(c)} for d, c in daily_series.items()]

    day_counts = df["day_name"].value_counts().to_dict()
    weekly = [{"day": d, "count": int(day_counts.get(d, 0))} for d in WEEKDAY_ORDER]

    # 7 x 24 weekly heatmap
    heatmap_counts = Counter(zip(df["day_name"].tolist(), df["hour"].tolist()))
    heatmap = [
        {"day": d, "hour": h, "count": int(heatmap_counts.get((d, h), 0))}
        for d in WEEKDAY_ORDER
        for h in range(24)
    ]

    monthly_series = df.groupby("month").size().sort_index()
    monthly = [{"month": str(m), "count": int(c)} for m, c in monthly_series.items()]

    yearly_series = df.groupby("year").size().sort_index()
    yearly = [{"year": str(y), "count": int(c)} for y, c in yearly_series.items()]

    weekend_count = int(df["is_weekend"].sum())
    weekday_count = int(len(df) - weekend_count)
    total = len(df)

    period_counts = Counter(_classify_day_period(int(h)) for h in df["hour"].tolist())
    day_periods = [
        {"period": p, "count": int(period_counts.get(p, 0))}
        for p in ("Morning", "Afternoon", "Evening", "Night")
    ]

    most_active_dates = [
        {"date": str(d), "count": int(c)}
        for d, c in daily_series.sort_values(ascending=False).head(5).items()
    ]

    # Inactive periods exceeding inactivity_gap_hours
    inactive_periods: List[Dict[str, Any]] = []
    min_gap_seconds = inactivity_gap_hours * 3600.0
    for idx in range(1, len(timestamps)):
        prev_dt = timestamps[idx - 1]
        curr_dt = timestamps[idx]
        gap_seconds = (curr_dt - prev_dt).total_seconds()
        if gap_seconds >= min_gap_seconds:
            inactive_periods.append(
                {
                    "start": prev_dt.isoformat(),
                    "end": curr_dt.isoformat(),
                    "duration_hours": round(gap_seconds / 3600.0, 2),
                }
            )
    inactive_periods.sort(key=lambda g: g["duration_hours"], reverse=True)

    return {
        "timestamped_message_count": total,
        "hourly": hourly,
        "daily": daily,
        "weekly": weekly,
        "heatmap": heatmap,
        "monthly": monthly,
        "yearly": yearly,
        "weekday_vs_weekend": {
            "weekday": weekday_count,
            "weekend": weekend_count,
            "weekday_percent": round((weekday_count / total) * 100.0, 2) if total else 0.0,
            "weekend_percent": round((weekend_count / total) * 100.0, 2) if total else 0.0,
        },
        "day_periods": day_periods,
        "most_active_dates": most_active_dates,
        "inactive_periods": inactive_periods[:10],
        "note": None,
    }
