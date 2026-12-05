import os

from core.files import project_folder, remove_folder
from core.runner import safe_environment
from core.safety import clean_idea, explain_error, scan_code, scan_project
from core.workflow import verify_and_fix

# ---- Test 1: cleaning the idea (offline) ----
print("Test 1 - clean_idea:", repr(clean_idea("  build   a \x00 todo\n app  ")))

for label, bad in (("empty", "   "), ("too long", "x" * 600)):
    try:
        clean_idea(bad)
        print(f"Test 2 - {label} idea rejected: FAILED")
    except ValueError:
        print(f"Test 2 - {label} idea rejected: OK")

# ---- Test 3: safe code passes the scan (offline) ----
safe_code = (
    "import json\n"
    "import sys\n"
    "from storage import load\n"
    "\n"
    "def f():\n"
    "    return json.dumps([1])\n"
)
print("Test 3 - safe code:", len(scan_code("snippet.py", safe_code, {"storage"})), "issues")

# ---- Test 4: unsafe code is caught (offline) ----
unsafe_code = (
    "import subprocess\n"
    "import requests\n"
    "import os\n"
    "os.system('dir')\n"
    "eval('1')\n"
    "x = os.environ\n"
)
issues = scan_code("snippet.py", unsafe_code, set())
print("Test 4 - unsafe code:", len(issues), "issues")
for line in issues:
    print("  " + line)

# ---- Test 5: a normal project passes (offline) ----
files = {"calc.py": "def add(a, b):\n    return a + b\n"}
tests = "import pytest\nfrom calc import add\n"
print("Test 5 - project scan:", len(scan_project(files, tests, "test_project.py")), "issues")

# ---- Test 6: normal list.remove() is NOT blocked (offline) ----
list_code = "tasks = [1, 2]\ntasks.remove(1)\n"
print("Test 6 - list.remove allowed:", len(scan_code("snippet.py", list_code, set())) == 0)

# ---- Test 7: friendly error messages (offline) ----
fake_error = RuntimeError("LLM failed after 5 attempts: 503 UNAVAILABLE high demand")
print("Test 7 - friendly error:", explain_error(fake_error).split(" (details")[0])

# ---- Test 8: secrets are hidden from generated code (offline) ----
os.environ["MY_SECRET_TOKEN"] = "abc123"
env = safe_environment()
print("Test 8 - secret hidden:", "MY_SECRET_TOKEN" not in env)
print("Test 8 - PATH still there:", "PATH" in env)

# ---- Test 9: LIVE demo - unsafe code is caught, then fixed (uses the API) ----
UNSAFE_CALC = '''import subprocess


def add(a, b):
    subprocess.run(["echo", "hi"])
    return a + b
'''

TESTS = '''from calc import add


def test_add():
    assert add(2, 3) == 5
'''

plan = {
    "project_name": "unsafe_demo",
    "description": "A module with a function add(a, b) that returns a + b.",
    "main_file": "calc.py",
    "files": [{"path": "calc.py", "purpose": "The add function"}],
}

print()
print("Test 9 - live demo: unsafe code must be caught and fixed")
result = verify_and_fix(plan, {"calc.py": UNSAFE_CALC}, TESTS, log=print, max_retries=3)

print()
print("RESULT:", "PASSED" if result["tests_passed"] else "FAILED")
left = scan_project(result["files"], result["test_code"], "test_project.py")
print("Issues left in the final code:", len(left))

remove_folder(project_folder("unsafe_demo"))