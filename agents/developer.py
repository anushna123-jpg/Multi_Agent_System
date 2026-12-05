import ast
import time

from agents.llm import call_llm

# The role and rules we give the Developer agent
DEVELOPER_SYSTEM = """
You are a senior Python developer. You write one complete file at a time.

Rules:
- Use Python 3 and ONLY the standard library.
- Write COMPLETE, working code. No placeholders, no "TODO", no "rest of code here".
- All project files live in ONE flat folder. To use another project file,
  import it by module name, for example: from storage import load_data
  (never use relative imports like "from .storage import ...").
- Put logic in functions that can be tested without typing input.
  Never run input() or print() at the top level of a file.
- If a function saves data to a file, let the file path be a parameter with a
  default value, so tests can pass a temporary path.
- The main file must have a main() function and end with:
  if __name__ == "__main__":
      main()
- Add a short comment or docstring to each function.

Output rules:
- Reply with the raw Python code ONLY.
- No explanations. No markdown code fences.
"""


def clean_code_text(text):
    """
    Remove markdown fences (```python ... ```) if the model added them.
    If there are no fences, return the text unchanged.
    """
    text = text.strip()

    if "```" not in text:
        return text

    lines = text.split("\n")

    # Find the opening fence
    start = None
    for index, line in enumerate(lines):
        if line.strip().startswith("```"):
            start = index
            break

    # Collect lines until the closing fence (or the end)
    body = []
    for line in lines[start + 1:]:
        if line.strip().startswith("```"):
            break
        body.append(line)

    return "\n".join(body).strip()


def check_syntax(code):
    """
    Check that code is valid Python WITHOUT running it.
    Returns None if the code is fine, or a short error message.
    """
    if not code.strip():
        return "The file is empty"

    try:
        ast.parse(code)
        return None
    except SyntaxError as error:
        return f"{error.msg} (line {error.lineno})"


def order_files(plan):
    """Put the main file LAST, so it can see the helper files already written."""
    main_file = plan["main_file"]
    helpers = [f for f in plan["files"] if f["path"] != main_file]
    main = [f for f in plan["files"] if f["path"] == main_file]
    return helpers + main


def build_prompt(plan, file_info, written_files):
    """Create the instructions for writing one file."""
    lines = []
    lines.append("Project: " + plan["project_name"])
    lines.append("Description: " + plan["description"])
    lines.append("Main file: " + plan["main_file"])
    lines.append("")
    lines.append("All files in this project:")
    for f in plan["files"]:
        lines.append("- " + f["path"] + ": " + f["purpose"])

    if written_files:
        lines.append("")
        lines.append("Files that are already written (use their exact function names):")
        for path, code in written_files.items():
            lines.append("")
            lines.append("----- " + path + " -----")
            lines.append(code)

    lines.append("")
    lines.append("Now write the COMPLETE code for this file: " + file_info["path"])
    lines.append("Its purpose: " + file_info["purpose"])
    return "\n".join(lines)


def write_one_file(plan, file_info, written_files, attempts=2):
    """
    Ask the AI for one file. If the code has a syntax error,
    tell the AI what is wrong and ask again.
    """
    prompt = build_prompt(plan, file_info, written_files)
    last_error = None

    for attempt in range(1, attempts + 1):
        reply = call_llm(DEVELOPER_SYSTEM, prompt)
        code = clean_code_text(reply)
        last_error = check_syntax(code)

        if last_error is None:
            return code

        print(f"  Syntax problem in {file_info['path']} "
              f"(attempt {attempt} of {attempts}): {last_error}")
        prompt = (
            build_prompt(plan, file_info, written_files)
            + f"\n\nYour previous code had this error: {last_error}. "
            + "Write the complete corrected file."
        )

    raise RuntimeError(f"Could not write valid code for {file_info['path']}: {last_error}")


def run_developer(plan, log=print):
    """
    Write every file in the plan.
    Returns a dictionary like {"calc.py": "code...", "main.py": "code..."}.
    `log` is a function used to report progress (we will reuse it in the UI).
    """
    written_files = {}

    for file_info in order_files(plan):
        log("Writing " + file_info["path"] + " ...")
        code = write_one_file(plan, file_info, written_files)
        written_files[file_info["path"]] = code

        # Short pause so we do not hit the free-tier rate limit
        time.sleep(2)

    return written_files