"""Load configuration without creating a model or making network requests."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def load_settings() -> dict:
    load_dotenv(PROJECT_ROOT / ".env")
    api_key = os.getenv("NVIDIA_API_KEY")
    if not api_key:
        raise ValueError("Set NVIDIA_API_KEY in .env before running a live example.")
    return {
        "api_key": api_key,
        "model": os.getenv("LLM_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b"),
        "base_url": os.getenv("LLM_BASE_URL", "https://integrate.api.nvidia.com/v1"),
        "timeout": float(os.getenv("LLM_TIMEOUT_SECONDS", "60")),
    }
