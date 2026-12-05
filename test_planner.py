from agents.planner import validate_plan, run_planner

# ---- Test 1: offline, no API call ----
# A deliberately messy plan to prove the validator cleans it
messy_plan = {
    "project_name": "My Cool App!!",
    "description": "A demo plan",
    "main_file": "does_not_exist.py",
    "files": [
        {"path": "app.py", "purpose": "main file"},
        {"path": "test_app.py", "purpose": "tests (should be removed)"},
        {"path": "README.md", "purpose": "docs (should be removed)"},
        {"path": "../evil.py", "purpose": "unsafe path (should be removed)"},
        {"path": "app.py", "purpose": "duplicate (should be removed)"},
        "helpers.py",
    ],
}

cleaned = validate_plan(messy_plan)
print("Test 1 - cleaned plan:")
print("  project_name:", cleaned["project_name"])
print("  main_file   :", cleaned["main_file"])
for f in cleaned["files"]:
    print("  file        :", f["path"])
print()

# ---- Test 2: asks Gemini for a real plan ----
print("Test 2 - asking the Planner...")
plan = run_planner("Build a command-line expense tracker with add, list, and total commands")

print("project_name:", plan["project_name"])
print("description :", plan["description"])
print("main_file   :", plan["main_file"])
print("files:")
for f in plan["files"]:
    print(" -", f["path"], "->", f["purpose"])