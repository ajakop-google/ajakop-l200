VENV = venv
PYTHON = $(VENV)/bin/python3
PIP = $(VENV)/bin/pip
ADK = $(VENV)/bin/adk

.PHONY: setup playground clean

setup: $(VENV)/bin/activate

$(VENV)/bin/activate: requirements.txt
	python3 -m venv $(VENV)
	$(PIP) install -r requirements.txt
	touch $(VENV)/bin/activate

playground: setup
	$(ADK) run app/agent.py

clean:
	rm -rf $(VENV)
	rm -f stories.db
