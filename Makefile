.PHONY: install run check pull-model demo-log

MODEL ?= qwen2.5-coder:7b

install:
	pip install -r requirements.txt
	@echo "✅  Python deps installed."

pull-model:
	ollama pull $(MODEL)
	@echo "✅  Model $(MODEL) ready."

check:
	cd src && python main.py --check

run:
	cd src && python main.py

demo-log:
	@echo "Generating synthetic error log to /tmp/demo.log …"
	@bash scripts/demo_log_generator.sh /tmp/demo.log &
	@LOG_PATH=/tmp/demo.log cd src && python main.py
