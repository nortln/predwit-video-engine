"""
Multi-key Groq AI client pool with automatic rate-limit cooldowns and model cascade.
Zero local LLM dependency; uses Groq's fast inference API.
"""

import json
import logging
import time
from typing import Any, Optional
from groq import Groq
import config

logger = logging.getLogger(__name__)


class GroqClientPool:
    """Manages one or more Groq API keys with automatic 429 failover and model fallback."""

    def __init__(self, api_keys: Optional[list[str]] = None):
        self.keys: list[str] = api_keys or list(config.GROQ_API_KEYS)
        self.cooldowns: dict[str, float] = {k: 0.0 for k in self.keys}
        self.clients: dict[str, Groq] = {k: Groq(api_key=k) for k in self.keys}
        self.idx = 0

    @property
    def is_configured(self) -> bool:
        return len(self.keys) > 0

    def _next_key(self) -> Optional[str]:
        if not self.keys:
            return None
        now = time.time()
        for i in range(len(self.keys)):
            pos = (self.idx + i) % len(self.keys)
            k = self.keys[pos]
            if now >= self.cooldowns[k]:
                self.idx = (pos + 1) % len(self.keys)
                return k
        shortest = min(self.keys, key=lambda k: self.cooldowns[k])
        wait = max(0.0, self.cooldowns[shortest] - now)
        if 0 < wait <= 12:
            time.sleep(wait + 0.5)
        return shortest

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.5,
        max_tokens: int = 1600,
    ) -> dict[str, Any]:
        """Execute a Groq chat completion expecting a JSON object response."""
        if not self.is_configured:
            raise RuntimeError("No GROQ_API_KEYS configured.")

        models = list(dict.fromkeys([model or config.GROQ_MODEL] + config.FALLBACK_GROQ_MODELS))
        last_err: Optional[Exception] = None

        for target_model in models:
            for _ in range(len(self.keys)):
                key = self._next_key()
                if not key:
                    break
                client = self.clients[key]
                try:
                    resp = client.chat.completions.create(
                        model=target_model,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        temperature=temperature,
                        max_tokens=max_tokens,
                        response_format={"type": "json_object"},
                    )
                    content = (resp.choices[0].message.content or "").strip()
                    return json.loads(content)
                except Exception as exc:
                    last_err = exc
                    msg = str(exc).lower()
                    if "429" in msg or "rate_limit" in msg or "too many requests" in msg:
                        self.cooldowns[key] = time.time() + 45
                        continue
                    if "401" in msg or "invalid_api_key" in msg:
                        self.cooldowns[key] = time.time() + 86400
                        continue
                    logger.warning("Groq error on %s: %s", target_model, exc)
                    break

        raise RuntimeError(f"All Groq keys/models failed. Last error: {last_err}")
