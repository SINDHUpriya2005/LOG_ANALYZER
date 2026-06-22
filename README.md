# LOG_ANALYZER — Local-First Self-Healing Log Pipeline

> Live demo: https://sindhupriya2005.github.io/LOG_ANALYZER/#setup

# ⚙ LOG_ANALYZER — Local-First Self-Healing Log Pipeline

> **Live Demo →** https://YOUR_USERNAME.github.io/LOG_ANALYZER/

Zero cloud. Zero API keys. Zero data leaving your machine.  
Watches server logs in real-time, calls a **local LLM via Ollama**, diagnoses the root cause, writes an idempotent bash fix, and optionally restarts your service — all on your hardware.

---

## Why this exists

Most AIOps tools send your logs to a third-party cloud API. This project proves you can run the full pipeline — ingestion → detection → LLM inference → remediation — entirely on-premise. No OpenAI key, no Anthropic key, no vendor lock-in.

---

## Architecture

```
[Your App]  ──logs──▶  [log_watcher.py]
                              │
                       regex detects ERROR /
                       HTTP 500 / CRITICAL /
                       OOMKilled / Traceback
                              │
                    ┌─────────▼──────────┐
                    │  OllamaClient      │
                    │  qwen2.5-coder:7b  │◀── runs 100% locally
                    └─────────┬──────────┘
                              │
                    ┌─────────▼──────────┐
                    │  Diagnosis JSON    │  root cause · severity
                    │  + bash fix script │  component · action
                    └─────────┬──────────┘
                              │
                    [subprocess.run(fix.sh)]
                              │
                        ✅ service restarted
```

---

## Features

| Feature | Detail |
|---|---|
| **Real-time tailing** | Python `seek(0,2)` tail — no polling delay |
| **6 error patterns** | `ERROR`, `CRITICAL`, `HTTP 5xx`, `OOMKilled`, tracebacks, connection failures |
| **Structured diagnosis** | LLM returns root cause, severity, component, recommended action |
| **Auto-generated fix** | Second LLM call writes idempotent `bash` with `set -euo pipefail` |
| **Cooldown guard** | Configurable timer prevents LLM thrash during error storms |
| **Dry-run by default** | Logs fix script without executing; set `auto_heal: true` to enable |
| **Config priority** | `config.yaml` → environment variables (env always wins) |

---

## Project Structure

```
LOG_ANALYZER/
├── index.html                  # GitHub Pages demo site
├── .nojekyll                   # Prevents Jekyll from mangling the HTML
├── config.yaml                 # All tunable settings
├── requirements.txt
├── Makefile                    # make check / run / demo-log
├── src/
│   ├── main.py                 # CLI entrypoint + health check
│   ├── log_watcher.py          # File tailer + pattern matching
│   ├── llm_client.py           # Ollama REST client (diagnose + write_fix)
│   ├── config.py               # Config dataclass (YAML + env vars)
│   └── logger.py               # Structured logging
└── scripts/
    └── demo_log_generator.sh   # Streams synthetic errors for testing
```

---

## Quick Start

### 1 — Install Ollama

```bash
# macOS / Linux
curl -fsSL https://ollama.com/install.sh | sh
ollama serve
```

### 2 — Pull a model

```bash
ollama pull qwen2.5-coder:7b    # recommended — best at bash + structured output
# alternatives:
ollama pull llama3:8b
ollama pull mistral:7b
```

### 3 — Install dependencies & configure

```bash
git clone https://github.com/YOUR_USERNAME/LOG_ANALYZER
cd LOG_ANALYZER
pip install -r requirements.txt

# Edit config.yaml — point log_path at your log file
```

### 4 — Run

```bash
make check      # verify Ollama is up and model is loaded
make run        # start watching logs
make demo-log   # built-in synthetic error generator for testing
```

---

## Configuration

Edit `config.yaml` or override with environment variables:

```yaml
log_path: "/var/log/myapp/server.log"   # file to watch
model: "qwen2.5-coder:7b"               # any Ollama model
auto_heal: false                         # set true to actually run fix scripts
cooldown_seconds: 60                     # min gap between LLM calls
fix_timeout_seconds: 30                  # bash script execution timeout
```

| Env Variable | Overrides |
|---|---|
| `LOG_PATH` | `log_path` |
| `OLLAMA_MODEL` | `model` |
| `AUTO_HEAL` | `auto_heal` |
| `COOLDOWN_SECONDS` | `cooldown_seconds` |

> ⚠️ **Set `auto_heal: true` only in a sandboxed environment.** Generated scripts are reviewed by the LLM but should be treated like any AI-generated code.

---

## How the LLM Prompts Work

**Diagnosis prompt** asks the model to return a structured block:
```
ROOT CAUSE: <one-sentence summary>
SEVERITY: critical | high | medium | low
COMPONENT: <service or subsystem>
EXPLANATION: <2-4 sentences>
RECOMMENDED_ACTION: <single most important fix>
```

**Fix prompt** instructs the model to output only valid bash — no markdown, no commentary outside `#` comments, idempotent, with `set -euo pipefail`.

---

## Tech Stack

`Python 3.10+` · `Ollama` · `Qwen 2.5 Coder 7B` · `Llama 3 8B` · `subprocess` · `threading` · `regex` · `PyYAML` · `systemd`

---

## ATS Keywords

`DevOps Automation` · `Self-Healing Systems` · `Log Aggregation` · `Local LLM Inference` · `Ollama` · `On-Premise AI` · `Shell Scripting` · `SRE` · `Process Management` · `Systems Engineering`

---

## License

MIT — use freely, attribution appreciated.
