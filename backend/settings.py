"""
LLM provider settings, read once from environment variables.

Which mode is active (Sovereign / Performance) is a choice of each organization,
stored with it: see organizations.ai_sovereign and /api/settings/ai-mode.
"""
import os
import logging
from typing import Optional

logger = logging.getLogger("govern_ai.settings")


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    return default


class Settings:
    """Single source of truth for runtime configuration."""

    def __init__(self) -> None:
        # Existing (do not change semantics)
        self.openai_api_key: str = os.environ.get("OPENAI_API_KEY", "")
        self.default_model: str = os.environ.get("LLM_MODEL", "openai/gpt-4o")

        # Sovereign — Apertus (Swiss AI Initiative)
        self._sovereign_enabled: bool = _env_bool("LLM_SOVEREIGN_ENABLED", False)
        self.sovereign_model: str = os.environ.get(
            "LLM_SOVEREIGN_MODEL", "publicai/swiss-ai/apertus-70b-instruct"
        )
        self.sovereign_base_url: str = os.environ.get(
            "LLM_SOVEREIGN_BASE_URL", "https://platform.publicai.co/v1"
        )
        self.publicai_api_key: str = os.environ.get("PUBLICAI_API_KEY", "")

    # ── Provider state ───────────────────────────────────────────────
    def wants_sovereign(self, org_choice: Optional[bool]) -> bool:
        """The organization's choice wins over the instance default (env)."""
        return self._sovereign_enabled if org_choice is None else bool(org_choice)

    @property
    def performance_configured(self) -> bool:
        return bool(self.openai_api_key)

    @property
    def sovereign_configured(self) -> bool:
        """True only when the sovereign provider has a usable API key."""
        return bool(self.publicai_api_key) and self.publicai_api_key != "your_publicai_api_key_here"

    # ── LLM routing ──────────────────────────────────────────────────
    def get_llm_model(self, org_choice: Optional[bool] = None) -> dict:
        """
        LLM call kwargs for an organization. Falls back to the default model when
        sovereign mode is off or its provider has no key; callers must show it.
        """
        if self.wants_sovereign(org_choice) and self.sovereign_configured:
            return {
                "provider": "sovereign",
                "model": self.sovereign_model,
                "api_base": self.sovereign_base_url,
                "api_key": self.publicai_api_key,
            }
        return {
            "provider": "performance",
            "model": self.default_model,
            "api_key": self.openai_api_key,
        }

    def get_fallback_model(self) -> dict:
        """Standard GPT-4o configuration used when sovereign call fails."""
        return {
            "provider": "performance",
            "model": self.default_model,
            "api_key": self.openai_api_key,
        }


# Module-level singleton
settings = Settings()
