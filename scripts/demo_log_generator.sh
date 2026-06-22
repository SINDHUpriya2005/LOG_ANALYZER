#!/usr/bin/env bash
# scripts/demo_log_generator.sh
# Streams synthetic log lines to a file, injecting errors periodically.
# Usage: bash demo_log_generator.sh /tmp/demo.log

set -euo pipefail
TARGET="${1:-/tmp/demo.log}"
truncate -s0 "$TARGET"

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$TARGET"; }

services=(auth-service api-gateway db-proxy cache-layer worker)
methods=(GET POST PUT DELETE)
paths=(/api/users /api/orders /health /metrics /api/products)

i=0
while true; do
  svc="${services[$((RANDOM % ${#services[@]}))]}"
  method="${methods[$((RANDOM % ${#methods[@]}))]}"
  path="${paths[$((RANDOM % ${#paths[@]}))]}"
  ms=$((RANDOM % 400 + 10))
  log "INFO  [$svc] ${method} ${path} 200 ${ms}ms"

  i=$((i + 1))

  # Every ~20 lines inject a realistic error sequence
  if (( i % 20 == 0 )); then
    log "WARN  [$svc] Slow query detected: SELECT * FROM orders took 4523ms"
    log "ERROR [$svc] Database connection pool exhausted (pool_size=10)"
    log "ERROR [$svc] Traceback (most recent call last):"
    log "ERROR [$svc]   File \"app.py\", line 142, in handle_request"
    log "ERROR [$svc]   psycopg2.OperationalError: FATAL: connection pool exhausted"
    log "CRITICAL [$svc] HTTP 500 — service unavailable, restarting …"
  fi

  sleep 0.4
done
