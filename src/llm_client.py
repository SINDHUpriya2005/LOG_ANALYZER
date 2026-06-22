"""
llm_client.py — Local LLM interface via Ollama REST API
Supports llama3, qwen2.5-coder, mistral, and any other model served by Ollama.
"""

import json
import urllib.request
import urllib.error
from typing import Optional

from config import Config
from logger import setup_logger

log = setup_logger("llm_client")

DIAGNOSE_PROMPT = """You are a senior DevOps / SRE engineer.
Analyze the following server log snippet and identify the ROOT CAUSE of the error.

## Trigger line
{trigger}

## Recent log context (last {n} lines)
```
{context}
```

Respond in this exact structure:
ROOT CAUSE: <one-sentence summary>
SEVERITY: <critical|high|medium|low>
COMPONENT: <which service or subsystem failed>
EXPLANATION: <2-4 sentences of technical detail>
RECOMMENDED_ACTION: <the single most important fix>
"""

FIX_PROMPT = """You are a senior DevOps / SRE engineer.
Write a self-contained bash fix script based on the diagnosis below.

## Diagnosis
{diagnosis}

## Log context
```
{context}
```

Rules:
- Output ONLY valid bash — no markdown, no commentary outside comments.
- Start with #!/usr/bin/env bash and set -euo pipefail.
- Add # comments explaining every non-trivial step.
- The script must be idempotent (safe to run multiple times).
- Common actions: restart a systemd service, clear a temp directory,
  rotate a log file, kill a zombie process, free disk space.
- If the fix requires human intervention, echo a clear instruction and exit 1.
"""


class OllamaClient:
    def __init__(self, cfg: Config):
        self.base_url = cfg.ollama_url.rstrip("/")
        self.model = cfg.model
        self.temperature = cfg.temperature
        self.max_tokens = cfg.max_tokens

    # ------------------------------------------------------------------ #
    # Public methods                                                       #
    # ------------------------------------------------------------------ #

    def diagnose(self, trigger_line: str, context: str) -> Optional[str]:
        prompt = DIAGNOSE_PROMPT.format(
            trigger=trigger_line,
            n=len(context.splitlines()),
            context=context,
        )
        return self._chat(prompt, system="You are a precise, factual SRE assistant.")

    def write_fix(self, diagnosis: str, context: str) -> Optional[str]:
        prompt = FIX_PROMPT.format(diagnosis=diagnosis, context=context)
        return self._chat(prompt, system="You output only valid bash scripts.")

    # ------------------------------------------------------------------ #
    # Internal                                                             #
    # ------------------------------------------------------------------ #

    def _chat(self, prompt: str, system: str = "") -> Optional[str]:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
            },
        }
        url = f"{self.base_url}/api/chat"
        data = json.dumps(payload).encode()

        try:
            req = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = json.loads(resp.read().decode())
                return body["message"]["content"].strip()
        except urllib.error.URLError as exc:
            log.error(
                "Cannot reach Ollama at %s — is it running? (%s)", url, exc
            )
        except (KeyError, json.JSONDecodeError) as exc:
            log.error("Unexpected Ollama response format: %s", exc)
        return None

    def health_check(self) -> bool:
        """Returns True if Ollama is reachable and the model is loaded."""
        try:
            url = f"{self.base_url}/api/tags"
            with urllib.request.urlopen(url, timeout=5) as resp:
                tags = json.loads(resp.read().decode())
                models = [m["name"] for m in tags.get("models", [])]
                if self.model not in models:
                    log.warning(
                        "Model '%s' not found. Available: %s",
                        self.model,
                        models,
                    )
                    return False
                return True
        except Exception as exc:
            log.error("Ollama health check failed: %s", exc)
            return False
