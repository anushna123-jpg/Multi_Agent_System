import shutil

from agents.tester import TEST_FILE_NAME, run_tester
from core.files import WORKSPACE, project_folder, save_file, save_project
from core.runner import run_pytest


def show(title, passed, output):
    """Print the result and the last line of pytest's output."""
    lines = output.strip().splitlines()
    last_line = lines[-1] if lines else "(no output)"
    print(title, "-> passed =", passed)
    print("    last line:", last_line)


# ---- Tests 1 to 3: the runner itself (offline, no API) ----
print("Testing the pytest runner...")

save_project("_runner_test", {
    "test_ok.py": "def test_ok():\n    assert 1 + 1 == 2\n",
})
passed, output = run_pytest(project_folder("_runner_test"))
show("Test 1 (a passing test)", passed, output)

save_project("_runner_test", {
    "test_bad.py": "def test_bad():\n    assert 1 + 1 == 3\n",
})
passed, output = run_pytest(project_folder("_runner_test"))
show("Test 2 (a failing test)", passed, output)

save_project("_runner_test", {
    "test_loop.py": "def test_loop():\n    while True:\n        pass\n",
})
passed, output = run_pytest(project_folder("_runner_test"), timeout=3)
show("Test 3 (an infinite loop)", passed, output)

shutil.rmtree(project_folder("_runner_test"), ignore_errors=True)
print()

# ---- Test 4: the Tester agent writes tests for the Step 5 calculator ----
calc_folder = WORKSPACE / "calculator"

if not calc_folder.exists():
    print("workspace/calculator was not found.")
    print("Run 'python test_developer.py' first (Step 5), then run this again.")
    raise SystemExit

# Read the calculator's code files from disk
files = {}
for path in calc_folder.glob("*.py"):
    if not path.name.startswith("test_"):
        files[path.name] = path.read_text(encoding="utf-8")

plan = {
    "project_name": "calculator",
    "description": (
        "A command-line calculator. Usage: python main.py add 2 3 "
        "prints the result. Supports add, subtract, multiply, divide. "
        "divide raises ValueError when dividing by zero."
    ),
}

print("Test 4 - asking the Tester to write tests for:", ", ".join(files))
test_code = run_tester(plan, files)

save_file(calc_folder, TEST_FILE_NAME, test_code)
print("Saved", TEST_FILE_NAME, "(" + str(len(test_code.splitlines())) + " lines)")

print("Running pytest on the calculator...")
passed, output = run_pytest(calc_folder)

print()
print("RESULT:", "PASSED" if passed else "FAILED")
print(output)