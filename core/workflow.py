import time

from agents.debugger import run_debugger
from agents.developer import run_developer
from agents.planner import run_planner
from agents.tester import TEST_FILE_NAME, run_tester
from core.files import save_project
from core.runner import run_pytest
from core.safety import clean_idea, explain_error, scan_project


def summary_line(output):
    """Return the last line of pytest's output, like '3 failed, 2 passed in 0.05s'."""
    if output.startswith("SAFETY CHECK FAILED"):
        return "safety check failed, code not run"

    lines = [line for line in output.strip().splitlines() if line.strip()]
    return lines[-1] if lines else "(no output)"


def save_all(project_name, files, test_code):
    """Save the source files AND the test file into workspace/<project_name>/."""
    all_files = dict(files)
    all_files[TEST_FILE_NAME] = test_code
    return save_project(project_name, all_files)


def check_and_test(folder, files, test_code):
    """
    First scan the code for dangerous things. If it looks safe, run pytest.
    Returns (passed, output), the same as run_pytest.
    """
    problems = scan_project(files, test_code, TEST_FILE_NAME)

    if problems:
        message = (
            "SAFETY CHECK FAILED. The code was NOT run because it uses "
            "things that are not allowed:\n"
            + "\n".join("- " + problem for problem in problems)
            + "\nRewrite the code without these. Allowed: the Python standard "
            "library only, with no network, no subprocess, no deleting files, "
            "no reading environment variables, and no eval or exec."
        )
        return False, message

    return run_pytest(folder)


def verify_and_fix(plan, files, test_code, log=print, max_retries=3):
    """
    The self-healing loop:
      safety scan + tests -> if they fail, ask the Debugger -> save the fix -> again.
    Stops when tests pass or after max_retries Debugger attempts.
    Returns a dictionary describing the final state.
    """
    files = dict(files)
    retries = 0

    folder = save_all(plan["project_name"], files, test_code)
    log("Tester: running safety scan and tests ...")
    passed, output = check_and_test(folder, files, test_code)

    while not passed and retries < max_retries:
        retries += 1
        log(f"Tests FAILED ({summary_line(output)}). "
            f"Debugger attempt {retries} of {max_retries} ...")

        changes, why = run_debugger(plan, files, test_code, output)

        if not changes:
            log("  Debugger gave no usable fix this time.")
            continue

        if why:
            log("  Why: " + why)

        # Apply the fixes
        for path, code in changes.items():
            if path == TEST_FILE_NAME:
                test_code = code
            else:
                files[path] = code
            log("  Debugger changed " + path)

        folder = save_all(plan["project_name"], files, test_code)

        # Short pause so we do not hit the free-tier rate limit
        time.sleep(2)

        passed, output = check_and_test(folder, files, test_code)

    if passed:
        log(f"Tests PASSED ({summary_line(output)})")
    else:
        log(f"Tests still failing after {retries} attempts ({summary_line(output)})")

    return {
        "plan": plan,
        "files": files,
        "test_code": test_code,
        "test_output": output,
        "tests_passed": passed,
        "retries": retries,
        "folder": folder,
    }


def run_team(user_prompt, log=print, max_retries=3):
    """
    The whole team, start to finish:
    Planner -> Developer -> Tester -> (Debugger loop).
    """
    # A bad idea raises ValueError with a friendly message
    idea = clean_idea(user_prompt)

    # Keep the number of fix attempts between 0 and 5
    max_retries = max(0, min(int(max_retries), 5))

    try:
        log("Planner: making a plan ...")
        plan = run_planner(idea)
        log(f"Plan ready: {plan['project_name']} ({len(plan['files'])} files)")

        files = run_developer(plan, log)

        log("Tester: writing tests ...")
        test_code = run_tester(plan, files)

        result = verify_and_fix(plan, files, test_code, log, max_retries)

    except Exception as error:
        # Replace scary API errors with a short, friendly message
        raise RuntimeError(explain_error(error)) from error

    result["prompt"] = idea
    return result