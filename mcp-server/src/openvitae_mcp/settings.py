"""Connection settings, read from the environment."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field


@dataclass
class Settings:
    """Connection settings. See the README for what each variable does."""

    url: str
    api_token: str | None = None
    email: str | None = None
    password: str | None = None
    extra_headers: dict[str, str] = field(default_factory=dict)
    timeout: float = 30.0

    @classmethod
    def from_env(cls) -> Settings:
        url = os.environ.get("OPENVITAE_URL", "http://localhost:8000").rstrip("/")
        raw_headers = os.environ.get("OPENVITAE_HEADERS", "").strip()
        headers: dict[str, str] = {}
        if raw_headers:
            parsed = json.loads(raw_headers)
            if not isinstance(parsed, dict):
                raise ValueError("OPENVITAE_HEADERS must be a JSON object")
            headers = {str(k): str(v) for k, v in parsed.items()}
        return cls(
            url=url,
            api_token=os.environ.get("OPENVITAE_API_TOKEN") or None,
            email=os.environ.get("OPENVITAE_EMAIL") or None,
            password=os.environ.get("OPENVITAE_PASSWORD") or None,
            extra_headers=headers,
        )
