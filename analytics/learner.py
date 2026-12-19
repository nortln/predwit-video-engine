"""
Performance Tracking, CSV Importer & Self-Learning Engine.
Learns from historical engagement, retention, completion rate, and follower growth
(not raw views alone) to weight future format selection, hooks, durations, and narration styles.
"""

import csv
import io
from collections import defaultdict
from typing import Any
from db.store import EngineStore


def compute_growth_score(row: dict[str, Any]) -> float:
    """Weighted score prioritizing retention, completion, saves/shares, and follower growth."""
    views = max(1, int(row.get("views", 0)))
    retention = float(row.get("retention_pct", 0.0))
    completion = float(row.get("completion_rate", 0.0))
    eng_rate = float(row.get("engagement_rate", 0.0))
    follower_rate = (int(row.get("new_followers", 0)) / views) * 1000.0
    return round((retention * 0.35) + (completion * 0.35) + (eng_rate * 2.0) + (follower_rate * 1.5), 2)


class PerformanceLearner:
    def __init__(self, store: EngineStore):
        self.store = store

    def compute_insights(self) -> dict[str, Any]:
        rows = self.store.list_analytics(limit=500)
        if not rows:
            return {
                "sample_count": 0,
                "format_bonus": {},
                "best_format": None,
                "best_narration_style": "analytical",
                "ideal_duration_sec": 26,
                "top_videos": [],
            }

        fmt_scores: dict[str, list[float]] = defaultdict(list)
        style_scores: dict[str, list[float]] = defaultdict(list)
        durations: list[tuple[float, float]] = []

        scored_rows = []
        for r in rows:
            gs = compute_growth_score(r)
            fmt_scores[r["format_type"]].append(gs)
            style = (r.get("script") or {}).get("narration_style", "analytical")
            style_scores[style].append(gs)
            if r.get("duration_sec"):
                durations.append((float(r["duration_sec"]), gs))
            scored_rows.append({**r, "growth_score": gs})

        fmt_avg = {k: round(sum(v) / len(v), 2) for k, v in fmt_scores.items()}
        overall_avg = sum(fmt_avg.values()) / max(1, len(fmt_avg))
        format_bonus = {k: round((v - overall_avg) * 0.4, 2) for k, v in fmt_avg.items()}

        best_format = max(fmt_avg.items(), key=lambda x: x[1])[0] if fmt_avg else None
        style_avg = {k: sum(v) / len(v) for k, v in style_scores.items()}
        best_style = max(style_avg.items(), key=lambda x: x[1])[0] if style_avg else "analytical"

        ideal_dur = 26
        if durations:
            top_durs = sorted(durations, key=lambda x: x[1], reverse=True)[:max(1, len(durations) // 3)]
            ideal_dur = round(sum(d for d, _ in top_durs) / len(top_durs))

        scored_rows.sort(key=lambda x: x["growth_score"], reverse=True)
        return {
            "sample_count": len(rows),
            "format_avg_growth_score": fmt_avg,
            "format_bonus": format_bonus,
            "best_format": best_format,
            "best_narration_style": best_style,
            "ideal_duration_sec": ideal_dur,
            "top_videos": [
                {
                    "job_id": r["job_id"],
                    "title": r["title"],
                    "platform": r["platform"],
                    "views": r["views"],
                    "retention_pct": r["retention_pct"],
                    "completion_rate": r["completion_rate"],
                    "growth_score": r["growth_score"],
                }
                for r in scored_rows[:5]
            ],
        }

    def import_csv(self, csv_text: str) -> int:
        """
        Import platform analytics CSV with columns:
        job_id,platform,recorded_date,views,avg_watch_duration,retention_pct,completion_rate,likes,comments,shares,saves,new_followers
        """
        reader = csv.DictReader(io.StringIO(csv_text))
        count = 0
        for row in reader:
            job_id = int(row["job_id"])
            platform = row.get("platform", "tiktok").strip().lower()
            self.store.record_analytics(job_id, platform, row)
            count += 1
        return count
