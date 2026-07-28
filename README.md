# Plot Generator AI Agent

An AI agent built with Google ADK to generate and refine story plots.

## Setup

1.  Create and activate virtual environment:
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

2.  Install dependencies:
    ```bash
    # Due to corp-airlock, use gpkg wrapper if available, or standard pip
    # PATH=$PWD/venv/bin:$PATH gpkg pip install google-adk
    pip install -r requirements.txt
    ```

3.  Set environment variables:
    ```bash
    export GEMINI_API_KEY="your-api-key"
    export STORY_WRITER_API_KEY="simulated-key"
    ```

## Running

Use the Makefile targets:

```bash
make playground
```

## Testing

```bash
python3 -m unittest discover tests
```
