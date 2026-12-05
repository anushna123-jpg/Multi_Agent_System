import argparse
import sys
import time

from core.workflow import run_team, summary_line

MAX_IDEA_LENGTH = 500
MAX_RETRIES_ALLOWED = 5


def parse_args():
    """Read what the user typed after 'python main.py'."""
    parser = argparse.ArgumentParser(
        description="Multi-agent software team: describe an app, and the "
                    "agents plan, write, test, and fix it."
    )
    parser.add_argument(
        "idea",
        nargs="*",
        help="the app to build, for example: build a todo CLI app",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        help="how many times the Debugger may try to fix failing tests (default 3)",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # Join the words, so quotes are optional: python main.py build a calculator
    idea = " ".join(args.idea).strip()

    # If nothing was typed, ask for it
    if not idea:
        idea = input("What app should the team build? ").strip()

    if not idea:
        print("No idea given, so there is nothing to build.")
        return 1

    if len(idea) > MAX_IDEA_LENGTH:
        print(f"That idea is too long ({len(idea)} characters). "
              f"Please keep it under {MAX_IDEA_LENGTH}.")
        return 1

    # Keep retries between 0 and 5
    retries = max(0, min(args.retries, MAX_RETRIES_ALLOWED))

    started = time.time()

    def log(message):
        """Print a progress message with the seconds since we started."""
        elapsed = int(time.time() - started)
        print(f"[{elapsed:>3}s] {message}", flush=True)

    print("=" * 60)
    print("MULTI-AGENT SOFTWARE TEAM")
    print("Idea:", idea)
    print("=" * 60)

    try:
        result = run_team(idea, log=log, max_retries=retries)
    except KeyboardInterrupt:
        print("\nStopped by you (Ctrl + C).")
        return 1
    except Exception as error:
        print("\nThe team stopped because of an error:")
        print("  ", error)
        print("Tip: wait a minute and try again. Free API limits are the usual cause.")
        return 1

    # ---- Final summary ----
    plan = result["plan"]
    seconds = int(time.time() - started)
    status = "PASSED" if result["tests_passed"] else "FAILED"

    print()
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print("Tests            :", status, "-", summary_line(result["test_output"]))
    print("Debugger attempts:", result["retries"])
    print("Time taken       :", seconds, "seconds")
    print("Saved in         :", result["folder"])
    print("Files:")
    for path in result["files"]:
        print("  -", path)
    print("  - test_project.py (tests)")
    print()
    print("Run the app:")
    print(f"  python workspace\\{plan['project_name']}\\{plan['main_file']}")
    print("Run its tests:")
    print(f"  python -m pytest workspace\\{plan['project_name']} -q")

    if not result["tests_passed"]:
        print()
        print("The tests still fail. AI output varies, so running the same")
        print("command again often fixes it.")
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())