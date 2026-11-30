"""Environment configuration for Gemini."""

import os

from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class LLMConfig:

    api_key: str = field(repr=False)
    model: str = "gemini-3.5-flash-lite"
    timeout_seconds: float = 60.0

    def __post_init__(self):

        if not self.model.strip():
            raise ValueError("Model name cannot be empty.")

        if not 0 < self.timeout_seconds <= 300:
            raise ValueError(
                "Timeout must be between 0 and 300 seconds."
            )

    @property
    def is_configured(self) -> bool:

        return bool(
            self.api_key.strip()
            and self.model.strip()
        )

    @classmethod
    def from_environment(cls):

        load_dotenv(
            PROJECT_ROOT / ".env",
            override=False,
            encoding="utf-8-sig",
        )

        return cls(
            api_key=os.getenv(
                "GEMINI_API_KEY", ""
            ).strip(),

            model=os.getenv(
                "GEMINI_MODEL",
                "gemini-3.5-flash-lite",
            ).strip(),

            timeout_seconds=float(
                os.getenv("GEMINI_TIMEOUT", "60")
            ),
        )
