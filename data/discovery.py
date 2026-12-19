"""
Intelligent Content Discovery & Opportunity Scoring Engine.
Identifies and prioritizes daily video opportunities across 5 reusable formats:
  A: sports_intelligence    - Matchup analytics, probabilities, odds vs model edge
  B: statistical_discovery  - Unusual statistical patterns, anomalies, form/HT splits
  C: sports_storytelling    - Narrative arc around high-stakes fixtures or streaks
  D: product_demo           - Authentic Predwit platform feature showcase
  E: daily_briefing         - Concise daily verified sports roundup

Never fabricates data; skips opportunities when required facts are missing.
"""

import hashlib
import logging
from typing import Any
from db.store import EngineStore
import config

logger = logging.getLogger(__name__)

PRIORITY_LEAGUES = {
    "Premier League": 1.0,
    "UEFA Champions League": 1.0,
    "La Liga": 0.95,
    "Serie A": 0.92,
    "Bundesliga": 0.90,
    "Ligue 1": 0.88,
    "UEFA Europa League": 0.88,
    "NBA": 1.0,
    "Euroleague": 0.85,
    "ATP": 0.82,
    "MLB": 0.80,
}

MARQUEE_TEAMS = {
    "real madrid", "barcelona", "atletico madrid", "arsenal", "liverpool",
    "manchester city", "manchester united", "chelsea", "tottenham",
    "inter", "ac milan", "juventus", "napoli", "bayern munich",
    "borussia dortmund", "psg", "paris saint germain",
    "lakers", "warriors", "celtics", "knicks", "nuggets",
}

PREDWIT_FEATURES = [
    {
        "feature_id": "ai_ticket_intelligence",
        "title": "How Predwit Audits Any Betting Slip in Seconds",
        "subtitle": "Upload a screenshot. Spot hidden risk legs before kickoff.",
        "steps": [
            "Upload your ticket screenshot to Predwit AI",
            "Predwit extracts every match and market automatically",
            "Each leg is scored against historical form and implied odds",
            "Flagged high-risk legs are highlighted with safer alternatives",
        ],
        "metric_label": "Real-time multi-market slip audit",
    },
    {
        "feature_id": "ai_match_chat",
        "title": "Ask Predwit AI Before Kickoff",
        "subtitle": "Data-backed match breakdowns without guesswork.",
        "steps": [
            "Open any upcoming fixture inside Predwit",
            "Ask Predwit AI about form, goal splits, or implied value",
            "Review verified probabilities and key risk factors",
        ],
        "metric_label": "Football, Basketball, Tennis & Baseball coverage",
    },
]


class ContentDiscoveryEngine:
    """Discovers, scores, and rotates high-value daily video opportunities."""

    def __init__(self, store: EngineStore):
        self.store = store

    def discover(
        self,
        snapshot: dict[str, Any],
        run_date: str,
        limit: int = 4,
        learned_weights: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        enabled_sports = set(self.store.get_setting("enabled_sports", config.ENABLED_SPORTS))
        enabled_formats = set(self.store.get_setting("enabled_formats", config.ENABLED_FORMATS))
        recent_formats = self.store.get_recent_formats(limit=6)
        weights = learned_weights or {}

        candidates: list[dict[str, Any]] = []
        games = [g for g in snapshot.get("games", []) if g.get("sport") in enabled_sports]

        # 1. Format A: Sports Intelligence (matches with both prediction & real odds)
        if "sports_intelligence" in enabled_formats:
            for g in games:
                pred = g.get("prediction")
                odds = g.get("odds") or {}
                if not pred or not (pred.get("winner") or pred.get("best_picks")):
                    continue
                if not (odds.get("home") or odds.get("over_2_5")):
                    continue
                score = self._score_match(g, "sports_intelligence", recent_formats, weights)
                candidates.append(self._make_candidate(
                    run_date=run_date,
                    format_type="sports_intelligence",
                    sport=g["sport"],
                    title=f"{g['home_team']} vs {g['away_team']} — {g['league']} Breakdown",
                    score=score,
                    key_suffix=f"match_{g.get('id') or g['home_team']}_{g['away_team']}",
                    payload={"match": g, "source": "predwit_games_api"},
                ))

        # 2. Format B: Statistical Discovery (significant implied prob vs confidence gap, or lopsided odds/goals)
        if "statistical_discovery" in enabled_formats:
            for g in games:
                pred = g.get("prediction") or {}
                implied = g.get("implied_probabilities") or {}
                conf = pred.get("winner_confidence") or pred.get("over_confidence")
                home_pct = implied.get("home_pct")
                if conf and home_pct and abs(conf - home_pct) >= 8.0:
                    score = self._score_match(g, "statistical_discovery", recent_formats, weights) + 8.0
                    candidates.append(self._make_candidate(
                        run_date=run_date,
                        format_type="statistical_discovery",
                        sport=g["sport"],
                        title=f"The Numbers Behind {g['home_team']} vs {g['away_team']}",
                        score=score,
                        key_suffix=f"stat_{g.get('id') or g['home_team']}_{g['away_team']}",
                        payload={
                            "match": g,
                            "edge_delta_pct": round(conf - home_pct, 1),
                            "model_confidence_pct": conf,
                            "market_implied_pct": home_pct,
                            "source": "predwit_games_api",
                        },
                    ))

        # 3. Format C: Sports Storytelling (high-profile league fixtures with rich conclusion/context)
        if "sports_storytelling" in enabled_formats:
            for g in games:
                pred = g.get("prediction") or {}
                conclusion = (pred.get("conclusion") or "").strip()
                if len(conclusion) >= 35 and g.get("league") in PRIORITY_LEAGUES:
                    score = self._score_match(g, "sports_storytelling", recent_formats, weights) + 4.0
                    candidates.append(self._make_candidate(
                        run_date=run_date,
                        format_type="sports_storytelling",
                        sport=g["sport"],
                        title=f"Why {g['home_team']} vs {g['away_team']} Matters Today",
                        score=score,
                        key_suffix=f"story_{g.get('id') or g['home_team']}_{g['away_team']}",
                        payload={"match": g, "source": "predwit_games_api"},
                    ))

        # 4. Format E: Daily Sports Briefing (verified slate summary if >= 3 games)
        if "daily_briefing" in enabled_formats and len(games) >= 3:
            top_games = sorted(
                games,
                key=lambda x: PRIORITY_LEAGUES.get(x.get("league", ""), 0.4),
                reverse=True,
            )[:5]
            brief_score = 72.0 + self._rotation_bonus("daily_briefing", recent_formats) + weights.get("format_bonus", {}).get("daily_briefing", 0.0)
            candidates.append(self._make_candidate(
                run_date=run_date,
                format_type="daily_briefing",
                sport="multi",
                title=f"Predwit Daily Sports Briefing — {run_date}",
                score=round(brief_score, 2),
                key_suffix=f"briefing_{run_date}",
                payload={
                    "date": run_date,
                    "sport_counts": snapshot.get("sport_counts", {}),
                    "featured_games": top_games,
                    "source": "predwit_games_api",
                },
            ))

        # 5. Format D: Predwit Product Demo (rotates periodically, avoids back-to-back)
        if "product_demo" in enabled_formats and "product_demo" not in recent_formats[:2]:
            feat = PREDWIT_FEATURES[hash(run_date) % len(PREDWIT_FEATURES)]
            demo_score = 68.0 + self._rotation_bonus("product_demo", recent_formats)
            candidates.append(self._make_candidate(
                run_date=run_date,
                format_type="product_demo",
                sport="platform",
                title=feat["title"],
                score=round(demo_score, 2),
                key_suffix=f"demo_{feat['feature_id']}_{run_date}",
                payload={"feature": feat, "source": "predwit_platform_verified"},
            ))

        # Deduplicate against already-created jobs and pick diverse top N
        candidates.sort(key=lambda c: c["score"], reverse=True)
        selected: list[dict[str, Any]] = []
        used_matches: set[str] = set()
        used_formats: dict[str, int] = {}

        for cand in candidates:
            if len(selected) >= limit:
                break
            if self.store.job_exists(cand["job_key"]):
                continue
            match_obj = cand["payload"].get("match")
            if match_obj:
                m_id = f"{match_obj.get('home_team')}_{match_obj.get('away_team')}"
                if m_id in used_matches:
                    continue
                used_matches.add(m_id)
            fmt = cand["format_type"]
            if used_formats.get(fmt, 0) >= 2:
                continue
            used_formats[fmt] = used_formats.get(fmt, 0) + 1
            selected.append(cand)

        return selected

    def _score_match(
        self,
        game: dict[str, Any],
        format_type: str,
        recent_formats: list[str],
        weights: dict[str, Any],
    ) -> float:
        league_w = PRIORITY_LEAGUES.get(game.get("league", ""), 0.45) * 40.0
        pred = game.get("prediction") or {}
        conf = pred.get("winner_confidence") or pred.get("over_confidence") or 60.0
        conf_w = min(float(conf), 95.0) * 0.35
        visual_w = 10.0 if (game.get("home_logo") and game.get("away_logo")) else 3.0
        status = (game.get("status") or "").upper()
        upcoming_w = 25.0 if status in ("NS", "TBD", "") else (-20.0 if status in ("FT", "AET", "PEN", "ENDED") else 0.0)
        home_l = (game.get("home_team") or "").lower()
        away_l = (game.get("away_team") or "").lower()
        marquee_w = 18.0 if any(t in home_l or t in away_l for t in MARQUEE_TEAMS) else 0.0
        rot_w = self._rotation_bonus(format_type, recent_formats)
        learn_w = float(weights.get("format_bonus", {}).get(format_type, 0.0))
        return round(league_w + conf_w + visual_w + upcoming_w + marquee_w + rot_w + learn_w, 2)

    @staticmethod
    def _rotation_bonus(format_type: str, recent_formats: list[str]) -> float:
        if not recent_formats:
            return 8.0
        if recent_formats[0] == format_type:
            return -12.0
        if format_type not in recent_formats[:3]:
            return 10.0
        return 0.0

    @staticmethod
    def _make_candidate(
        run_date: str,
        format_type: str,
        sport: str,
        title: str,
        score: float,
        key_suffix: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        raw_key = f"{run_date}:{format_type}:{key_suffix}".lower()
        job_key = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()[:24]
        return {
            "job_key": job_key,
            "run_date": run_date,
            "format_type": format_type,
            "sport": sport,
            "title": title,
            "score": score,
            "payload": payload,
        }
