#!/usr/bin/env python3
"""
main.py — Entry point for the Log Analyzer & Self-Healing Pipeline
Usage:
    python main.py                    # uses config.yaml + env vars
    python main.py --config my.yaml   # custom config file
    python main.py --check            # health check only
"""

import argparse
import sys

from config import Config
from log_watcher import LogWatcher
from llm_client import OllamaClient
from logger import setup_logger

log = setup_logger("main")


def main():
    parser = argparse.ArgumentParser(description="Local-First Log Analyzer")
    parser.add_argument("--config", default="config.yaml", help="Path to config YAML")
    parser.add_argument(
        "--check", action="store_true", help="Health-check Ollama and exit"
    )
    args = parser.parse_args()

    cfg = Config.from_file(args.config)
    log.info("Configuration loaded:")
    log.info("  log_path      = %s", cfg.log_path)
    log.info("  ollama_url    = %s", cfg.ollama_url)
    log.info("  model         = %s", cfg.model)
    log.info("  auto_heal     = %s", cfg.auto_heal)
    log.info("  cooldown      = %ds", cfg.cooldown_seconds)

    client = OllamaClient(cfg)

    if not client.health_check():
        log.error(
            "\n\nOllama is not running or model '%s' is missing.\n"
            "Fix with:\n"
            "  1. Install Ollama: https://ollama.com\n"
            "  2. ollama pull %s\n"
            "  3. ollama serve\n",
            cfg.model,
            cfg.model,
        )
        sys.exit(1)

    if args.check:
        log.info("✅  Health check passed. Ollama is ready.")
        sys.exit(0)

    watcher = LogWatcher(cfg)
    watcher.start()


if __name__ == "__main__":
    main()
