import subprocess
import os

env = os.environ.copy()

result = subprocess.run(
    ["venv/bin/adk", "eval", "app", "tests/eval/evalsets/plot_agent_evalset.json", "--config_file_path=tests/eval/test_config.json"],




    env=env
)


print("STDOUT:")
print(result.stdout)
print("STDERR:")
print(result.stderr)
print("Return Code:", result.returncode)
