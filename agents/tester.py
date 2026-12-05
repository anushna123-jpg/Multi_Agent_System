from agents.developer import check_syntax, clean_code_text
from agents.llm import call_llm

# The name of the test file the Tester creates inside each project
TEST_FILE_NAME = "test_project.py"

# The role and rules we give the Tester agent
TESTER_SYSTEM = """
You are a senior Python test engineer. You write pytest tests.

Rules:
- Write ONE test file using pytest and the standard library only.
- Import the project's modules by name, for example: from calc import add
  (never use relative imports).
- Write the tests from the project DESCRIPTION: test what the program SHOULD
  do. Use the code only to find the exact function names and parameters.
- Write between 5 and 10 small tests. Include normal cases, edge cases,
  and error cases. Use pytest.raises for expected errors.
- Tests must be deterministic: no network, no random values, no waiting.
- NEVER call input(). NEVER call a function that waits for the user.
- If code saves or loads files, use the tmp_path fixture and pass a path
  inside it. Never touch real data files.
- Test main() only if it is simple, using monkeypatch (to set sys.argv)
  and capsys (to read printed output).
- Do not import anything that is not installed by default with Python,
  except pytest.

Output rules:
- Reply with the raw Python code ONLY.
- No explanations. No markdown code fences.
"""


def build_prompt(plan, files):
    """Create the instructions for the Tester: description plus all the code."""
    lines = []
    lines.append("Project: " + plan["project_name"])
    lines.append("Description: " + plan["description"])
    lines.append("")
    lines.append("The project's code files:")

    for path, code in files.items():
        lines.append("")
        lines.append("----- " + path + " -----")
        lines.append(code)

    lines.append("")
    lines.append("Write the pytest file now. It will be saved as " + TEST_FILE_NAME)
    return "\n".join(lines)


def run_tester(plan, files, attempts=2):
    """
    Ask the AI to write a pytest file for the project.
    Returns the test code as text. Checks the syntax and retries if broken.
    """
    base_prompt = build_prompt(plan, files)
    prompt = base_prompt
    last_error = None

    for attempt in range(1, attempts + 1):
        reply = call_llm(TESTER_SYSTEM, prompt)
        test_code = clean_code_text(reply)
        last_error = check_syntax(test_code)

        if last_error is None:
            return test_code

        print(f"  Syntax problem in the tests (attempt {attempt} of {attempts}): {last_error}")
        prompt = (
            base_prompt
            + f"\n\nYour previous test code had this error: {last_error}. "
            + "Write the complete corrected test file."
        )

    raise RuntimeError(f"Could not write valid tests: {last_error}")