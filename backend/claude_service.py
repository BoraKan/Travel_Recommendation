"""
LLM Service - Uses OpenRouter Chat Completions API (offline-first project).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Dict, Any

import requests
from dotenv import load_dotenv

# Load .env from project root (same level as /backend)
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

SYSTEM_PROMPT = (
    "You are a helpful travel assistant. "
    "You MUST follow the rules in the user message. "
    "Never invent cities. Only use cities provided inside [CITIES]."
)


class ClaudeService:
    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
        self.model = os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet")

        if not self.api_key:
            raise RuntimeError("OPENROUTER_API_KEY is missing. Put it in project_root/.env")

        self.endpoint = f"{self.base_url}/chat/completions"

    def chat(self, message: str, city_context: str, user_preferences: Optional[Dict[str, Any]] = None) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            # recommended by OpenRouter (safe even if ignored)
            "HTTP-Referer": "http://127.0.0.1:8000",
            "X-Title": "travel_system_2",
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"{city_context}\n\n{message}"},
            ],
            "temperature": 0.6,
            "max_tokens": 450,
        }

        r = requests.post(self.endpoint, headers=headers, json=payload, timeout=60)
        if r.status_code != 200:
            raise RuntimeError(f"OpenRouter error {r.status_code}: {r.text}")

        data = r.json()
        return data["choices"][0]["message"]["content"].strip()


_claude_service: Optional[ClaudeService] = None


def get_claude_service() -> ClaudeService:
    global _claude_service
    if _claude_service is None:
        _claude_service = ClaudeService()
    return _claude_service


def reset_claude_service():
    global _claude_service
    _claude_service = None
