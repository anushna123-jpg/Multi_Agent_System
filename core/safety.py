import ast
import re
import sys
from pathlib import Path

MAX_IDEA_LENGTH = 500

# Standard-library modules that can touch the network, run programs,
# or do other risky things. Generated apps do not need them.
BLOCKED_MODULES = {
    "subprocess", "socket", "ssl", "socketserver", "urllib", "http",
    "ftplib", "smtplib", "imaplib", "poplib", "telnetlib", "xmlrpc",
    "ctypes", "multiprocessing", "shutil", "webbrowser", "importlib",
    "runpy", "pty", "pickle", "marshal",
}

# Built-in functions that run text as code
BLOCKED_BUILTIN_CALLS = {"eval", "exec", "compile", "__import__"}

# Things inside the "os" module that run programs, delete files,
# or read secrets from the environment
BLOCKED_OS_NAMES = {
    "system", "popen", "kill", "killpg", "startfile",
    "remove", "unlink", "rmdir", "removedirs",
    "environ", "getenv", "putenv",
}


def is_blocked_os_name(name):
    """True for risky os functions, including exec* and spawn* families."""
    return name in BLOCKED_OS_NAMES or name.startswith(("exec", "spawn"))


def clean_idea(text):
    """
    Clean the user's app idea.
    Removes control characters and extra spaces.
    Raises ValueError (with a friendly message) if it is empty or too long.
    """
    text = str(text or "")

    # Keep only printable characters (plus newline and tab)
    text = "".join(ch for ch in text if ch.isprintable() or ch in "\n\t")

    # Turn any run of spaces, tabs, and newlines into a single space
    text = re.sub(r"\s+", " ", text).strip()

    if not text:
        raise ValueError("Please describe the app first.")

    if len(text) > MAX_IDEA_LENGTH:
        raise ValueError(
            f"The idea is too long ({len(text)} characters). "
            f"Please keep it under {MAX_IDEA_LENGTH}."
        )

    return text


def scan_code(filename, code, local_modules):
    """
    Read one file's code (WITHOUT running it) and list the problems.
    Returns a list of text lines like "calc.py line 3: import of 'socket' is not allowed".
    local_modules = names of the project's own files, which are fine to import.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        return [f"{filename} line {error.lineno}: syntax error: {error.msg}"]

    # Allowed imports: the standard library, pytest, and the project's own
    # files, minus the risky modules above
    allowed = (
        set(sys.stdlib_module_names) | {"pytest", "_pytest"} | set(local_modules)
    ) - BLOCKED_MODULES

    found = []  # list of (line_number, message)

    for node in ast.walk(tree):

        # import x   /   import x.y
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top not in allowed:
                    found.append((node.lineno, f"import of '{top}' is not allowed"))

        # from x import y
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                continue  # relative import; the Developer was told not to use these

            top = (node.module or "").split(".")[0]
            if top not in allowed:
                found.append((node.lineno, f"import of '{top}' is not allowed"))

            # from os import system   (sneaking a blocked name in)
            if top == "os":
                for alias in node.names:
                    if is_blocked_os_name(alias.name):
                        found.append((node.lineno, f"'os.{alias.name}' is not allowed"))

        # eval(...), exec(...), and similar
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id in BLOCKED_BUILTIN_CALLS:
                found.append((node.lineno, f"call to '{func.id}' is not allowed"))

        # os.system, os.environ, os.remove, ...
        elif isinstance(node, ast.Attribute):
            if (
                isinstance(node.value, ast.Name)
                and node.value.id == "os"
                and is_blocked_os_name(node.attr)
            ):
                found.append((node.lineno, f"'os.{node.attr}' is not allowed"))

    # Sort by line number and remove duplicates
    found = sorted(set(found))
    return [f"{filename} line {line}: {message}" for line, message in found]


def scan_project(files, test_code, test_file_name):
    """
    Scan every source file and the test file.
    Returns a list of problems (an empty list means the code looks safe).
    """
    local_modules = {Path(name).stem for name in files}
    local_modules.add(Path(test_file_name).stem)

    problems = []
    for name, code in files.items():
        problems.extend(scan_code(name, code, local_modules))
    problems.extend(scan_code(test_file_name, test_code, local_modules))

    return problems[:10]  # keep the message short for the AI


def explain_error(error):
    """Turn a scary technical error into a short, friendly message."""
    text = str(error)
    lower = text.lower()

    if "429" in text or "resource_exhausted" in lower or "quota" in lower:
        friendly = "The free API limit was reached. Wait 1 to 2 minutes and try again."
    elif "503" in text or "unavailable" in lower or "high demand" in lower:
        friendly = "Google's model is busy right now. Wait a minute and try again."
    elif "404" in text or "not_found" in lower:
        friendly = "The Gemini model name was not found. Update MODEL_NAME in agents/llm.py."
    elif "api_key" in lower or "api key" in lower or "403" in text or "permission_denied" in lower:
        friendly = "The API key is missing or was rejected. Check your .env file."
    else:
        return text

    # Keep a short piece of the original message for debugging
    return friendly + " (details: " + text[:150] + ")"