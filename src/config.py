"""
config.py — Central configuration via env vars or config.yaml
"""

import os
import yaml
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Config:
    # ── Paths ──────────────────────────────────────────────────────────
    log_path: str = "/var/log/app/server.log"
    fix_script_path: str = "/tmp/healer/fix.sh"

    # ── Ollama ─────────────────────────────────────────────────────────
    ollama_url: str = "http://localhost:11434"
    model: str = "qwen2.5-coder:7b"       # or llama3:8b, mistral:7b …
    temperature: float = 0.1               # low = deterministic fixes
    max_tokens: int = 1024

    # ── Behaviour ──────────────────────────────────────────────────────
    auto_heal: bool = False                # set True to actually run scripts
    cooldown_seconds: int = 60             # min gap between LLM calls
    fix_timeout_seconds: int = 30

    # ── Alerting (optional) ────────────────────────────────────────────
    slack_webhook: str = ""
    email_to: str = ""

    # ------------------------------------------------------------------ #

    @classmethod
    def from_file(cls, path: str = "config.yaml") -> "Config":
        cfg = cls()
        p = Path(path)
        if p.exists():
            with open(p) as fh:
                data = yaml.safe_load(fh) or {}
            for k, v in data.items():
                if hasattr(cfg, k):
                    setattr(cfg, k, v)
        # Env vars take highest priority
        cfg._apply_env()
        return cfg

    def _apply_env(self):
        mapping = {
            "LOG_PATH": "log_path",
            "FIX_SCRIPT_PATH": "fix_script_path",
            "OLLAMA_URL": "ollama_url",
            "OLLAMA_MODEL": "model",
            "AUTO_HEAL": "auto_heal",
            "COOLDOWN_SECONDS": "cooldown_seconds",
        }
        for env_key, attr in mapping.items():
            val = os.environ.get(env_key)
            if val is not None:
                if attr == "auto_heal":
                    setattr(self, attr, val.lower() in ("1", "true", "yes"))
                elif attr in ("cooldown_seconds", "fix_timeout_seconds"):
                    setattr(self, attr, int(val))
                else:
                    setattr(self, attr, val)
