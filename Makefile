VENV = venv
PYTHON = $(VENV)/bin/python3
PIP = $(VENV)/bin/pip
ADK = $(VENV)/bin/adk

.PHONY: setup playground clean eval eval-golden

setup: $(VENV)/bin/activate

$(VENV)/bin/activate: requirements.txt
	python3 -m venv $(VENV)
	$(PIP) install -r requirements.txt
	touch $(VENV)/bin/activate

playground: setup
	$(ADK) run app/agent.py

eval: setup
	$(ADK) eval app tests/eval/evalsets/plot_agent_evalset.json --config_file_path=tests/eval/test_config.json

eval-golden: setup
	$(ADK) eval app tests/eval/evalsets/golden_evalset.json --config_file_path=tests/eval/test_config.json

clean:
	rm -rf $(VENV)
	rm -f stories.db
