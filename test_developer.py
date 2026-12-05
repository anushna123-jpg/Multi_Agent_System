import shutil

from agents.developer import clean_code_text, check_syntax, run_developer
from core.files import save_project, project_folder

# ---- Test 1: removing markdown fences (offline) ----
messy = "Here you go:\n```python\nprint('hi')\n```\nEnjoy!"
print("Test 1 - clean_code_text:")
print(clean_code_text(messy))
print()

# ---- Test 2: syntax checking (offline) ----
print("Test 2 - check_syntax:")
print("good code ->", check_syntax("x = 1 + 2"))
print("bad code  ->", check_syntax('print("hello"'))
print()

# ---- Test 3: unsafe paths are blocked (offline) ----
print("Test 3 - safe saving:")
try:
    save_project("_safety_test", {"../evil.py": "print(1)"})
    print("Blocked unsafe path: FAILED (it should have been blocked!)")
except ValueError:
    print("Blocked unsafe path: OK")
shutil.rmtree(project_folder("_safety_test"), ignore_errors=True)
print()

# ---- Test 4: the Developer writes real code (uses the API) ----
# A hand-written plan, so this test does not depend on the Planner.
# main.py is listed FIRST on purpose, to prove the Developer writes it LAST.
plan = {
    "project_name": "calculator",
    "description": (
        "A command-line calculator. Usage: python main.py add 2 3 "
        "prints the result. Supports add, subtract, multiply, divide."
    ),
    "main_file": "main.py",
    "files": [
        {
            "path": "main.py",
            "purpose": "Reads command-line arguments with sys.argv, calls the "
                       "functions in calc.py, and prints the result. Has a main() function.",
        },
        {
            "path": "calc.py",
            "purpose": "Functions add, subtract, multiply, divide. "
                       "divide raises ValueError when dividing by zero.",
        },
    ],
}

print("Test 4 - asking the Developer to write 2 files...")
files = run_developer(plan)

folder = save_project(plan["project_name"], files)

print()
for path, code in files.items():
    print(path, "->", len(code.splitlines()), "lines")
print("Saved to:", folder)