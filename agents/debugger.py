import re

from agents.developer import check_syntax, clean_code_text
from agents.llm import call_llm
from agents.tester import TEST_FILE_NAME

# The role and rules we give the Debugger agent
DEBUGGER_SYSTEM = """
You are a senior Python debugger. The project's tests failed. Find the
root cause and fix it.

Rules:
- The project DESCRIPTION is the source of truth for how the program
  should behave.
- Fix the SOURCE CODE so it matches the description and the tests pass.
- Change the test file ONLY if a test clearly contradicts the description
  (a wrong expectation). Never weaken or delete a test just to make it pass.
- Use Python 3 and ONLY the standard library. No relative imports.
- Return ONLY the files you changed, each with its COMPLETE new content.
- Never return a file you did not change.

Output format (exactly):
WHY: one sentence explaining the root cause
=== FILE: file_name.py ===
complete file content
=== END FILE ===
(repeat the FILE block for each changed file)

No other text. No markdown code fences.
"""

# Finds every "=== FILE: name === ... === END FILE ===" block in the reply
FILE_PATTERN = re.compile(
    r"=== FILE: ([^\n]+?) ===[ \t]*\n(.*?)\n=== END FILE ===",
    re.DOTALL,
)


def parse_debugger_reply(text):
    """
    Split the Debugger's reply into (why, changes).
    why     = a one-sentence explanation (or "" if missing)
    changes = a dictionary like {"calc.py": "new code..."}
    """
    why_match = re.search(r"WHY:\s*([^\n]+)", text)
    why = why_match.group(1).strip() if why_match else ""

    changes = {}
    for path, code in FILE_PATTERN.findall(text):
        changes[path.strip()] = clean_code_text(code)

    return why, changes


def build_prompt(plan, files, test_code, test_output):
    """Create the instructions for the Debugger: description, code, tests, error."""
    lines = []
    lines.append("Project: " + plan["project_name"])
    lines.append("Description: " + plan["description"])
    lines.append("")
    lines.append("Source files:")

    for path, code in files.items():
        lines.append("")
        lines.append("----- " + path + " -----")
        lines.append(code)

    lines.append("")
    lines.append("----- " + TEST_FILE_NAME + " (the tests) -----")
    lines.append(test_code)
    lines.append("")
    lines.append("----- pytest output (the failure) -----")
    lines.append(test_output)
    lines.append("")
    lines.append("Fix the problem now, using the exact output format.")
    return "\n".join(lines)


def run_debugger(plan, files, test_code, test_output, attempts=2):
    """
    Ask the AI to fix the failing project.
    Returns (changes, why). changes is {} if no usable fix was produced.
    """
    base_prompt = build_prompt(plan, files, test_code, test_output)
    prompt = base_prompt

    # The Debugger may only change files that already exist
    allowed = set(files) | {TEST_FILE_NAME}

    for attempt in range(1, attempts + 1):
        reply = call_llm(DEBUGGER_SYSTEM, prompt)
        why, changes = parse_debugger_reply(reply)

        problem = None
        good = {}

        for path, code in changes.items():
            if path not in allowed:
                continue  # ignore files we do not know about

            error = check_syntax(code)
            if error:
                problem = f"{path} has a syntax error: {error}"
                break
            good[path] = code

        if problem is None and good:
            return good, why

        if problem is None:
            problem = "No valid FILE blocks were found. Use the exact output format."

        print(f"  Debugger reply problem (attempt {attempt} of {attempts}): {problem}")
        prompt = (
            base_prompt
            + f"\n\nYour previous reply had a problem: {problem}. "
            + "Reply again in the exact format."
        )

    return {}, ""