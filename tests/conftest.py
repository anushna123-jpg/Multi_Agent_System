import os

# The tests must never use your real API key.
# This dummy key is set BEFORE the project's code is imported, and
# load_dotenv() does not replace a variable that is already set.
os.environ.setdefault("GEMINI_API_KEY", "dummy-key-for-offline-tests")