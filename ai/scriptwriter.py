"""
Groq-powered Video Scriptwriter for Predwit Viral Content Engine.
Generates structured, retention-optimized short-form scripts (15-60s)
strictly grounded in the provided verified Predwit data payload.
Includes deterministic fallback if Groq API keys are not configured.
"""

import logging
from typing import Any
from ai.groq_client import GroqClientPool

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are the Lead Creative Director & Sports Broadcast Anchor for Predwit, a modern AI sports intelligence platform.
Write a crisp, high-retention 9:16 short-form video script (16 to 20 seconds, ~45 to 55 words total) for TikTok, YouTube Shorts, and Instagram Reels that sounds like a real human sports analyst on ESPN or Sky Sports.

STRICT RULES:
1. NEVER invent, estimate, or alter any statistic, score, team name, league, odd, or probability. Use ONLY numbers and facts present in the INPUT DATA JSON.
2. NEVER use raw betting shorthand, table codes, or the word "odds" in narration or hooks! NEVER write "1X", "X2", "1W", "2W", "12", "BTTS", "O1.5", or "5W-0D-0L". Always translate them into natural spoken English with the real team names (e.g., "Real Madrid to win or draw", "five straight wins", "both teams to score").
3. NEVER promise guaranteed wins, profits, or risk-free betting. Frame insights as sports intelligence and data analysis.
4. HOOK RETENTION (0-3s): Open with a curiosity gap or surprising pre-match tension using the team names (e.g., "Nobody is talking about this stat before Real Madrid kicks off today."). Never spoil the conclusion in the hook.
5. ENGAGEMENT OUTRO: End with a sharp football-debate question (e.g., "Do Real Madrid dominate today, or can Alaves shock them? What's your final score?")—avoid the words "bet", "odds", "gamble", or "prediction" so TikTok stays 100% editorial.
6. Keep sentences punchy, natural, and conversational for voice narration (no emojis, no truncated sentences).
6. Return ONLY valid JSON matching this exact schema:
{
  "hook": "1-sentence opening hook (max 14 words)",
  "narration_segments": [
    {"id": "hook", "text": "...", "sfx": "boom|whoosh|ding|none", "visual_beat": "hook"},
    {"id": "insight_1", "text": "...", "sfx": "whoosh|ding|none", "visual_beat": "stat_card"},
    {"id": "insight_2", "text": "...", "sfx": "ding|none", "visual_beat": "comparison"},
    {"id": "outro", "text": "...", "sfx": "shutter|none", "visual_beat": "outro"}
  ],
  "key_stats": [
    {"label": "Short Label", "value": "Exact Value", "accent": true}
  ],
  "tiktok_title": "Short punchy TikTok caption (max 120 chars)",
  "tiktok_hashtags": ["#sportsanalytics", "#footballstats", "#predwit"],
  "youtube_title": "YouTube Shorts title (max 70 chars)",
  "youtube_description": "Concise YouTube Shorts description (2-3 lines)",
  "narration_style": "analytical|storyteller|energetic",
  "target_duration_sec": 18
}"""


class ScriptWriter:
    def __init__(self, groq_pool: GroqClientPool):
        self.groq = groq_pool

    def generate_script(
        self,
        format_type: str,
        title: str,
        payload: dict[str, Any],
        learned_hints: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if self.groq.is_configured:
            try:
                user_prompt = (
                    f"FORMAT: {format_type}\n"
                    f"WORKING TITLE: {title}\n"
                    f"LEARNED PREFERENCES: {learned_hints or {}}\n"
                    f"VERIFIED INPUT DATA JSON:\n{payload}"
                )
                script = self.groq.chat_json(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    temperature=0.45,
                    max_tokens=1400,
                )
                if script.get("narration_segments"):
                    script["generated_by"] = "groq"
                    return script
            except Exception as exc:
                logger.warning("Groq script generation failed (%s); using deterministic fallback.", exc)

        return self._deterministic_fallback(format_type, title, payload)

    def _deterministic_fallback(
        self,
        format_type: str,
        title: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Produces a clean, strictly factual script without LLM calls."""
        if format_type == "product_demo":
            feat = payload.get("feature", {})
            steps = feat.get("steps", [])
            return {
                "hook": feat.get("title", title),
                "narration_segments": [
                    {"id": "hook", "text": feat.get("title", title), "sfx": "boom", "visual_beat": "hook"},
                    {"id": "insight_1", "text": ". ".join(steps[:2]) if steps else feat.get("subtitle", ""), "sfx": "whoosh", "visual_beat": "stat_card"},
                    {"id": "insight_2", "text": ". ".join(steps[2:]) if len(steps) > 2 else feat.get("metric_label", ""), "sfx": "ding", "visual_beat": "comparison"},
                    {"id": "outro", "text": "Explore Predwit for data-first sports analysis.", "sfx": "shutter", "visual_beat": "outro"},
                ],
                "key_stats": [{"label": "Platform", "value": "Predwit AI", "accent": True}],
                "tiktok_title": f"{feat.get('title', title)} #predwit",
                "tiktok_hashtags": ["#predwit", "#sportsanalytics", "#sportstech"],
                "youtube_title": feat.get("title", title)[:70],
                "youtube_description": f"{feat.get('subtitle', '')}\n\nPowered by Predwit Sports Intelligence.",
                "narration_style": "analytical",
                "target_duration_sec": 24,
                "generated_by": "deterministic_fallback",
            }

        if format_type == "daily_briefing":
            games = payload.get("featured_games", [])
            names = [f"{g['home_team']} versus {g['away_team']}" for g in games[:3]]
            return {
                "hook": f"Here are the top {len(games)} matchups on today's Predwit slate.",
                "narration_segments": [
                    {"id": "hook", "text": f"Here are the top {len(games)} matchups on today's Predwit slate.", "sfx": "boom", "visual_beat": "hook"},
                    {"id": "insight_1", "text": f"Headline fixtures include {', '.join(names)}.", "sfx": "whoosh", "visual_beat": "stat_card"},
                    {"id": "outro", "text": "Follow for daily verified sports briefings from Predwit.", "sfx": "shutter", "visual_beat": "outro"},
                ],
                "key_stats": [{"label": "Featured Fixtures", "value": str(len(games)), "accent": True}],
                "tiktok_title": f"Today's Top {len(games)} Matchups | Predwit Briefing",
                "tiktok_hashtags": ["#sportsbriefing", "#football", "#predwit"],
                "youtube_title": f"Daily Sports Briefing: {len(games)} Key Fixtures",
                "youtube_description": "Daily verified sports briefing powered by Predwit.",
                "narration_style": "energetic",
                "target_duration_sec": 22,
                "generated_by": "deterministic_fallback",
            }

        m = payload.get("match", {})
        home = m.get("home_team", "Home")
        away = m.get("away_team", "Away")
        league = m.get("league", "League")
        pred = m.get("prediction") or {}
        implied = m.get("implied_probabilities") or {}
        pick = pred.get("best_picks") or pred.get("winner") or "Matchup"
        conf = pred.get("winner_confidence")
        conf_txt = f" with {conf}% model confidence" if conf else ""
        imp_txt = f" Market implied home probability sits at {implied['home_pct']}%." if implied.get("home_pct") else ""

        hook_map = {
            "statistical_discovery": f"Here is something unusual in the numbers for {home} versus {away}.",
            "sports_storytelling": f"{home} meets {away} in {league}, and the data tells a clear story.",
        }
        hook = hook_map.get(format_type, f"{home} versus {away} in {league}: here is what the data shows.")

        key_stats = []
        if conf:
            key_stats.append({"label": "Model Confidence", "value": f"{conf}%", "accent": True})
        if implied.get("home_pct"):
            key_stats.append({"label": "Market Implied Home", "value": f"{implied['home_pct']}%", "accent": False})
        if pick:
            key_stats.append({"label": "Key Angle", "value": str(pick), "accent": True})

        raw_conclusion = (pred.get("conclusion") or f"A key {league} clash to watch closely.").strip()
        first_sentence = raw_conclusion.split(". ")[0].rstrip(".") + "."

        return {
            "hook": hook,
            "narration_segments": [
                {"id": "hook", "text": hook, "sfx": "boom", "visual_beat": "hook"},
                {"id": "insight_1", "text": f"Predwit highlights {pick}{conf_txt}.{imp_txt}", "sfx": "whoosh", "visual_beat": "stat_card"},
                {"id": "insight_2", "text": first_sentence, "sfx": "ding", "visual_beat": "comparison"},
                {"id": "outro", "text": "Follow Predwit for daily data-backed sports insights.", "sfx": "shutter", "visual_beat": "outro"},
            ],
            "key_stats": key_stats,
            "tiktok_title": f"{home} vs {away} — {league} Data Breakdown",
            "tiktok_hashtags": ["#sportsanalytics", "#football", "#predwit"],
            "youtube_title": f"{home} vs {away} | {league} Stats",
            "youtube_description": f"Data breakdown for {home} vs {away} in {league}. Powered by Predwit.",
            "narration_style": "analytical",
            "target_duration_sec": 26,
            "generated_by": "deterministic_fallback",
        }
