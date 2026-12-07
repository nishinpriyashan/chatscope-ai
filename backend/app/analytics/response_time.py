from collections import defaultdict
from statistics import mean, median
from typing import Any, Dict, List


def compute_response_times(
    messages: List[Dict[str, Any]],
    inactivity_minutes: int = 60,
) -> Dict[str, Any]:
    """
    Calculate cross-participant reply latency metrics within a configurable window.

    Consecutive messages from the same participant are ignored when identifying replies.
    Gaps exceeding `inactivity_minutes` start a new session rather than counting as a reply delay.
    """
    ordered = sorted(
        [
            m for m in messages
            if not m.get("is_system_message")
            and m.get("participant")
            and m.get("timestamp_dt") is not None
        ],
        key=lambda m: m["timestamp_dt"],
    )

    if len(ordered) < 2:
        return {
            "inactivity_threshold_minutes": inactivity_minutes,
            "total_replies_analyzed": 0,
            "average_response_seconds": None,
            "median_response_seconds": None,
            "fastest_response_seconds": None,
            "slowest_response_seconds": None,
            "by_participant": {},
            "by_hour": [{"hour": h, "average_seconds": None, "reply_count": 0} for h in range(24)],
            "comparison": [],
            "methodology": (
                f"Reply latency measures elapsed time between consecutive timestamped messages "
                f"from different participants within {inactivity_minutes} minutes. "
                f"It does not measure reading or typing duration."
            ),
        }

    threshold_seconds = inactivity_minutes * 60.0
    all_latencies: List[float] = []
    participant_latencies: Dict[str, List[float]] = defaultdict(list)
    participant_opportunities: Dict[str, int] = defaultdict(int)
    hour_latencies: Dict[int, List[float]] = defaultdict(list)

    all_participants = sorted({str(m["participant"]) for m in ordered})

    prev_msg = ordered[0]
    for curr_msg in ordered[1:]:
        prev_sender = str(prev_msg["participant"])
        curr_sender = str(curr_msg["participant"])

        if curr_sender != prev_sender:
            delta_sec = (curr_msg["timestamp_dt"] - prev_msg["timestamp_dt"]).total_seconds()
            if 0 <= delta_sec <= threshold_seconds:
                all_latencies.append(delta_sec)
                participant_latencies[curr_sender].append(delta_sec)
                hour_latencies[curr_msg["timestamp_dt"].hour].append(delta_sec)
                participant_opportunities[curr_sender] += 1
            else:
                # Previous message received no timely reply within the active window
                for p in all_participants:
                    if p != prev_sender:
                        participant_opportunities[p] += 1
        prev_msg = curr_msg

    by_participant: Dict[str, Dict[str, Any]] = {}
    comparison: List[Dict[str, Any]] = []
    for p in all_participants:
        vals = participant_latencies.get(p, [])
        opps = max(participant_opportunities.get(p, 0), len(vals))
        avg_s = round(mean(vals), 2) if vals else None
        med_s = round(median(vals), 2) if vals else None
        fast_s = round(min(vals), 2) if vals else None
        slow_s = round(max(vals), 2) if vals else None
        rate = round((len(vals) / opps) * 100.0, 2) if opps > 0 else 0.0

        row = {
            "participant": p,
            "reply_count": len(vals),
            "average_response_seconds": avg_s,
            "median_response_seconds": med_s,
            "fastest_response_seconds": fast_s,
            "slowest_response_seconds": slow_s,
            "response_rate_percent": rate,
        }
        by_participant[p] = row
        comparison.append(row)

    comparison.sort(
        key=lambda r: (
            r["average_response_seconds"] if r["average_response_seconds"] is not None else float("inf")
        )
    )

    by_hour = []
    for h in range(24):
        vals = hour_latencies.get(h, [])
        by_hour.append(
            {
                "hour": h,
                "reply_count": len(vals),
                "average_seconds": round(mean(vals), 2) if vals else None,
            }
        )

    return {
        "inactivity_threshold_minutes": inactivity_minutes,
        "total_replies_analyzed": len(all_latencies),
        "average_response_seconds": round(mean(all_latencies), 2) if all_latencies else None,
        "median_response_seconds": round(median(all_latencies), 2) if all_latencies else None,
        "fastest_response_seconds": round(min(all_latencies), 2) if all_latencies else None,
        "slowest_response_seconds": round(max(all_latencies), 2) if all_latencies else None,
        "by_participant": by_participant,
        "by_hour": by_hour,
        "comparison": comparison,
        "methodology": (
            f"Reply latency measures elapsed time between consecutive timestamped messages "
            f"from different participants within {inactivity_minutes} minutes. "
            f"Consecutive messages from the same participant are grouped as one turn. "
            f"This reflects reply gap, not actual time spent reading or typing."
        ),
    }
