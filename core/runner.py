import os
import subprocess
import sys

# Keep the error text short enough to send to the AI later
MAX_OUTPUT_CHARS = 4000

# Environment variables whose names contain these words are hidden
# from the generated code (so it can never read your API key)
SENSITIVE_WORDS = ("KEY", "TOKEN", "SECRET", "PASSWORD", "PASSWD", "CREDENTIAL")


def safe_environment():
    """
    Make a copy of the environment variables WITHOUT any secrets.
    The generated code runs with this copy, not with your real one.
    """
    env = {}
    for name, value in os.environ.items():
        upper = name.upper()
        if any(word in upper for word in SENSITIVE_WORDS):
            continue
        env[name] = value

    env["PYTHONIOENCODING"] = "utf-8"       # so Windows does not choke on symbols
    env["PYTHONDONTWRITEBYTECODE"] = "1"    # do not create __pycache__ folders
    return env


def run_pytest(folder, timeout=30):
    """
    Run pytest inside a project folder.

    Returns two things: (passed, output)
      passed = True only if every test passed
      output = the text pytest printed (or a timeout message)
    """
    # sys.executable = the Python of our venv, so pytest is always found
    command = [
        sys.executable, "-m", "pytest",
        "-q",                    # short output
        "--tb=short",            # short error details
        "-p", "no:cacheprovider" # do not create a .pytest_cache folder
    ]

    try:
        result = subprocess.run(
            command,
            cwd=str(folder),              # run INSIDE the project folder
            capture_output=True,          # collect the printed text
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,              # stop runaway code
            stdin=subprocess.DEVNULL,     # keyboard input is closed
            env=safe_environment(),       # no secrets visible
        )
    except subprocess.TimeoutExpired:
        return False, (
            f"TIMEOUT: the tests ran longer than {timeout} seconds "
            "(probably an infinite loop)."
        )

    output = (result.stdout + "\n" + result.stderr).strip()

    # pytest exit codes: 0 = all passed, 1 = some failed, 5 = no tests found
    if result.returncode == 5:
        output = "No tests were found.\n" + output

    if len(output) > MAX_OUTPUT_CHARS:
        output = output[:MAX_OUTPUT_CHARS] + "\n...(output cut short)"

    passed = result.returncode == 0
    return passed, output