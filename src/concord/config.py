"""Configuration, all with development defaults."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CONCORD_", env_file=".env", extra="ignore")

    node_id: str = "n1"
    election_timeout_min_ms: int = Field(default=150, ge=1)
    election_timeout_max_ms: int = Field(default=300, ge=1)
    heartbeat_ms: int = Field(default=50, ge=1)
    seed: int = 42

    def model_post_init(self, context: object) -> None:
        if self.election_timeout_max_ms < self.election_timeout_min_ms:
            raise ValueError("election timeout max must be at least the minimum")
