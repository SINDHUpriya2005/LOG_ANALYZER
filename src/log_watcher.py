"""
log_watcher.py — Core log monitoring engine
Watches a target log file for error patterns and triggers LLM-based diagnosis.
"""

import time
import re
import subprocess
import threading
from pathlib import Path
from datetime import datetime
from collections import deque

from config import Config
from llm_client import OllamaClient
from logger import setup_logger

log = setup_logger("log_watcher")

ERROR_PATTERNS = [
    re.compile(r"(CRITICAL|FATAL)", re.IGNORECASE),
    re.compile(r"(ERROR|Exception|Traceback)", re.IGNORECASE),
    re.compile(r"(segfault|core dumped|killed)", re.IGNORECASE),
    re.compile(r"HTTP\s+5\d{2}"),
    re.compile(r"(OOMKilled|Out of memory)", re.IGNORECASE),
    re.compile(r"(connection refused|timeout expired)", re.IGNORECASE),
]

CONTEXT_LINES = 40          # lines of context fed to LLM


class LogWatcher:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.llm = OllamaClient(cfg)
        self._running = False
        self._cooldown_until = 0          # unix ts — prevents LLM thrash
        self._recent_lines: deque[str] = deque(maxlen=CONTEXT_LINES)

    # ------------------------------------------------------------------ #
    # Public API                                                           #
    # ------------------------------------------------------------------ #

    def start(self):
        self._running = True
        log.info("Log watcher started. Monitoring: %s", self.cfg.log_path)
        try:
            self._tail()
        except KeyboardInterrupt:
            log.info("Watcher stopped by user.")
        finally:
            self._running = False

    def stop(self):
        self._running = False

    # ------------------------------------------------------------------ #
    # Internal                                                             #
    # ------------------------------------------------------------------ #

    def _tail(self):
        path = Path(self.cfg.log_path)
        path.touch(exist_ok=True)

        with open(path, "r") as fh:
            fh.seek(0, 2)          # jump to end — ignore historical logs
            while self._running:
                line = fh.readline()
                if not line:
                    time.sleep(0.2)
                    continue
                line = line.rstrip()
                self._recent_lines.append(line)
                self._check_line(line)

    def _check_line(self, line: str):
        if time.time() < self._cooldown_until:
            return
        for pattern in ERROR_PATTERNS:
            if pattern.search(line):
                log.warning("⚠  Error detected: %s", line)
                self._cooldown_until = time.time() + self.cfg.cooldown_seconds
                # Run diagnosis in a background thread so the tail loop
                # doesn't block while the LLM is thinking.
                threading.Thread(
                    target=self._handle_error,
                    args=(line, list(self._recent_lines)),
                    daemon=True,
                ).start()
                break

    def _handle_error(self, trigger_line: str, context: list[str]):
        log.info("🤖  Sending %d log lines to local LLM …", len(context))
        context_blob = "\n".join(context)

        diagnosis = self.llm.diagnose(trigger_line, context_blob)
        if not diagnosis:
            log.error("LLM returned empty diagnosis — skipping.")
            return

        log.info("📋  Diagnosis received:\n%s", diagnosis)

        fix_script = self.llm.write_fix(diagnosis, context_blob)
        if not fix_script:
            log.error("LLM returned empty fix script — skipping.")
            return

        self._execute_fix(fix_script, diagnosis)

    def _execute_fix(self, script: str, diagnosis: str):
        if not self.cfg.auto_heal:
            log.info(
                "Auto-heal disabled. Fix script (not executed):\n%s", script
            )
            return

        script_path = Path(self.cfg.fix_script_path)
        script_path.parent.mkdir(parents=True, exist_ok=True)
        script_path.write_text(script)
        script_path.chmod(0o755)

        log.info("🔧  Executing fix script: %s", script_path)
        try:
            result = subprocess.run(
                ["bash", str(script_path)],
                capture_output=True,
                text=True,
                timeout=self.cfg.fix_timeout_seconds,
            )
            if result.returncode == 0:
                log.info("✅  Fix applied successfully.\n%s", result.stdout)
            else:
                log.error(
                    "❌  Fix script failed (rc=%d):\n%s",
                    result.returncode,
                    result.stderr,
                )
        except subprocess.TimeoutExpired:
            log.error("Fix script timed out after %ds.", self.cfg.fix_timeout_seconds)
        except Exception as exc:
            log.exception("Unexpected error running fix script: %s", exc)
