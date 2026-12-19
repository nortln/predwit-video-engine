"""
Predwit Backend Data Client.
Retrieves real fixtures, predictions, probabilities, odds, and historical stats
from Predwit's existing backend (HTTP API and/or Django ORM).
Never fabricates fixtures, odds, statistics, or results.
"""

import logging
import os
import sys
from datetime import datetime, timezone
from typing import Any, Optional
import requests
import config

logger = logging.getLogger(__name__)


class PredwitDataClient:
    """Unified read-only client for Predwit's existing backend services."""

    def __init__(self):
        self.api_base = config.PREDWIT_API_BASE
        self.headers = {"Accept": "application/json", "User-Agent": "PredwitVideoEngine/1.0"}
        if config.PREDWIT_API_TOKEN:
            self.headers["Authorization"] = f"Bearer {config.PREDWIT_API_TOKEN}"
        self._django_ready = False

    def _ensure_django(self) -> bool:
        if not config.PREDWIT_USE_DJANGO_ORM:
            return False
        if self._django_ready:
            return True
        try:
            backend_str = str(config.PREDWIT_BACKEND_DIR)
            if backend_str not in sys.path:
                sys.path.insert(0, backend_str)
            os.environ.setdefault("DJANGO_SETTINGS_MODULE", "predwit.settings")
            import django
            django.setup()
            self._django_ready = True
            return True
        except Exception as exc:
            logger.warning("Django ORM unavailable (%s); falling back to HTTP API.", exc)
            return False

    def _get_json(self, path: str, timeout: int = 12) -> Any:
        url = f"{self.api_base}/{path.lstrip('/')}"
        try:
            resp = requests.get(url, headers=self.headers, timeout=timeout)
            if resp.status_code == 200:
                return resp.json()
            logger.warning("GET %s returned HTTP %s", url, resp.status_code)
        except Exception as exc:
            logger.warning("GET %s failed: %s", url, exc)
        return None

    def fetch_games(self) -> list[dict[str, Any]]:
        """Fetch real upcoming/recent games with nested predictions and odds."""
        data = self._get_json("games/")
        if isinstance(data, list):
            return data
        if isinstance(data, dict) and isinstance(data.get("results"), list):
            return data["results"]
        return []

    def fetch_video_generator_picks(self, sport: str = "football") -> list[dict[str, Any]]:
        endpoint = "video-generator-nba/" if sport == "basketball" else "video-generator/"
        data = self._get_json(endpoint)
        return data if isinstance(data, list) else []

    def fetch_sport_counts(self) -> dict[str, int]:
        data = self._get_json("sport-game-counts/")
        return data if isinstance(data, dict) else {}

    def fetch_team_recent_stats(self, team_name: str, sport: str = "football") -> Optional[dict[str, Any]]:
        """Use Predwit's real_stats_service when Django ORM is enabled."""
        if not self._ensure_django():
            return None
        try:
            from predwit_ai.services.real_stats_service import get_team_recent_stats
            stats = get_team_recent_stats(team_name, sport=sport, limit=10)
            return stats or None
        except Exception as exc:
            logger.debug("real_stats_service lookup failed for %s: %s", team_name, exc)
            return None

    def collect_daily_snapshot(self) -> dict[str, Any]:
        """
        Collect a complete, verified daily snapshot from Predwit's backend.
        Returns normalized games, high-confidence picks, and sport counts.
        """
        games = self.fetch_games()
        vg_football = self.fetch_video_generator_picks("football")
        vg_basketball = self.fetch_video_generator_picks("basketball")
        counts = self.fetch_sport_counts()

        normalized_games = []
        for g in games:
            league_obj = g.get("league") or {}
            league_name = league_obj.get("name", "") if isinstance(league_obj, dict) else str(league_obj)
            preds = g.get("predictions") or []
            pred = preds[0] if isinstance(preds, list) and preds else (preds if isinstance(preds, dict) else {})

            # Compute implied probabilities ONLY from real odds if present
            home_odd = _to_float(g.get("home_odds"))
            draw_odd = _to_float(g.get("draw_odds"))
            away_odd = _to_float(g.get("away_odds"))
            implied = {}
            if home_odd and home_odd > 1.0:
                implied["home_pct"] = round(100.0 / home_odd, 1)
            if draw_odd and draw_odd > 1.0:
                implied["draw_pct"] = round(100.0 / draw_odd, 1)
            if away_odd and away_odd > 1.0:
                implied["away_pct"] = round(100.0 / away_odd, 1)

            normalized_games.append({
                "id": g.get("id"),
                "sport": (g.get("sport_type") or league_obj.get("sport_type") or "football").lower(),
                "league": league_name,
                "league_image": league_obj.get("image") if isinstance(league_obj, dict) else None,
                "home_team": g.get("home_team", ""),
                "away_team": g.get("away_team", ""),
                "home_logo": g.get("home_team_img") or "",
                "away_logo": g.get("away_team_img") or "",
                "date": g.get("date", ""),
                "status": g.get("status") or "",
                "venue": g.get("venue") or "",
                "city": g.get("city") or "",
                "country": g.get("country") or "",
                "home_score": g.get("home_score"),
                "away_score": g.get("away_score"),
                "halftime_score": g.get("halftime_score"),
                "home_rank": g.get("home_rank"),
                "away_rank": g.get("away_rank"),
                "odds": {
                    "home": home_odd,
                    "draw": draw_odd,
                    "away": away_odd,
                    "over_2_5": _to_float(g.get("over_2_5_odds") or g.get("over_odds")),
                    "under": _to_float(g.get("under_odds")),
                    "btts": _to_float(g.get("btts_odds")),
                },
                "implied_probabilities": implied,
                "prediction": {
                    "winner": pred.get("team_to_win_prediction"),
                    "winner_confidence": _to_float(pred.get("team_to_win_confidence")),
                    "over_prediction": pred.get("over_prediction"),
                    "over_confidence": _to_float(pred.get("over_confidence")),
                    "btts_prediction": pred.get("btts_prediction"),
                    "btts_confidence": _to_float(pred.get("btts_confidence")),
                    "best_picks": pred.get("best_picks"),
                    "conclusion": pred.get("conclusion") or "",
                } if pred else None,
            })

        return {
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "sport_counts": counts,
            "games": normalized_games,
            "featured_football": vg_football,
            "featured_basketball": vg_basketball,
        }


def _to_float(val: Any) -> Optional[float]:
    if val is None or val == "":
        return None
    try:
        return float(str(val).replace("%", "").strip())
    except (ValueError, TypeError):
        return None
