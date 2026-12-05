import re

from agents.json_helper import call_llm_json

# The role and rules we give the Planner agent
PLANNER_SYSTEM = """
You are a senior software planner. You turn a short app idea into a plan
that a developer can build.

Rules for the plan:
- The app must be written in Python 3 using ONLY the standard library.
- Keep it small: between 1 and 4 Python files.
- Put ALL files in ONE flat folder. No subfolders, so every path is just
  a file name like "todo.py".
- Do NOT include test files. Do NOT include README or non-Python files.
- Put the logic in functions that can be tested without typing input.
  Keep input() and print() only in the main file's main() function.
- The app must run from the command line: python <main_file>

Reply with JSON in exactly this shape:
{
  "project_name": "short_snake_case_name",
  "description": "one or two sentences about what the app does",
  "main_file": "the_file_that_starts_the_app.py",
  "files": [
    {"path": "file_name.py", "purpose": "what this file contains"}
  ]
}
"""

MAX_FILES = 6


def make_safe_name(name):
    """Turn any text into a safe folder name like 'todo_app'."""
    name = str(name).lower().strip()
    # Replace anything that is not a letter or number with an underscore
    name = re.sub(r"[^a-z0-9]+", "_", name).strip("_")
    return name or "my_project"


def is_safe_filename(path):
    """A safe path is a plain file name ending in .py. No folders, no tricks."""
    if not path.endswith(".py"):
        return False
    if "/" in path or "\\" in path or ".." in path or ":" in path:
        return False
    return True


def is_test_file(path):
    """Test files are the Tester agent's job, not the Planner's."""
    return path.startswith("test_") or path.endswith("_test.py")


def validate_plan(plan):
    """
    Check the plan from the AI and clean it up.
    Returns a clean plan dictionary, or raises ValueError if it is unusable.
    """
    if not isinstance(plan, dict):
        raise ValueError("Plan is not a JSON object")

    for key in ("description", "files"):
        if key not in plan:
            raise ValueError(f"Plan is missing the '{key}' field")

    if not isinstance(plan["files"], list):
        raise ValueError("'files' must be a list")

    clean_files = []
    seen_paths = set()

    for item in plan["files"]:
        # Accept both {"path": ..., "purpose": ...} and a plain "name.py" string
        if isinstance(item, str):
            item = {"path": item, "purpose": ""}
        if not isinstance(item, dict) or "path" not in item:
            continue

        path = str(item["path"]).strip()

        # Skip anything unsafe, non-Python, a test file, or a duplicate
        if not is_safe_filename(path):
            continue
        if is_test_file(path):
            continue
        if path in seen_paths:
            continue

        seen_paths.add(path)
        clean_files.append({"path": path, "purpose": str(item.get("purpose", "")).strip()})

    if not clean_files:
        raise ValueError("Plan has no usable Python files")

    # Keep the project small
    clean_files = clean_files[:MAX_FILES]

    # Make sure main_file really is one of the files
    all_paths = [f["path"] for f in clean_files]
    main_file = str(plan.get("main_file", "")).strip()
    if main_file not in all_paths:
        main_file = all_paths[0]

    return {
        "project_name": make_safe_name(plan.get("project_name", "my_project")),
        "description": str(plan["description"]).strip(),
        "main_file": main_file,
        "files": clean_files,
    }


def run_planner(user_prompt, attempts=2):
    """
    Turn the user's idea into a validated plan.
    If the plan is unusable, ask the AI again and tell it what was wrong.
    """
    prompt = "App idea: " + user_prompt
    last_error = None

    for attempt in range(1, attempts + 1):
        raw_plan = call_llm_json(PLANNER_SYSTEM, prompt)

        try:
            return validate_plan(raw_plan)
        except ValueError as error:
            last_error = error
            print(f"Plan check failed (attempt {attempt} of {attempts}): {error}")
            prompt = (
                "App idea: " + user_prompt
                + f"\n\nYour previous plan was rejected because: {error}. "
                + "Follow the rules exactly and try again."
            )

    raise RuntimeError(f"Planner could not make a usable plan: {last_error}")