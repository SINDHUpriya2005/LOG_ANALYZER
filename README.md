# LOG_ANALYZER — Local-First Self-Healing Log Pipeline

> Live demo: https://YOUR_USERNAME.github.io/LOG_ANALYZER/

Zero cloud, zero API keys. Watches server logs, calls a local LLM (via Ollama), writes a bash fix script, and restarts services automatically.

## Quick start

```bash
ollama pull qwen2.5-coder:7b
pip install -r requirements.txt
make check
make run
```

See the live demo site for full docs, architecture walkthrough, and interactive terminal simulation.
