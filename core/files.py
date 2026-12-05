import os
import shutil
import stat
import sys
import time
from pathlib import Path

# The workspace folder sits next to the "core" and "agents" folders
WORKSPACE = Path(__file__).resolve().parent.parent / "workspace"


def _clear_readonly_and_retry(function, path, error):
    """
    Called by shutil.rmtree when Windows refuses to delete something.
    We remove the read-only flag, then try that one delete again.
    """
    try:
        os.chmod(path, stat.S_IWRITE)
        function(path)
    except Exception:
        pass  # still locked; the retry loop below will deal with it


def remove_folder(folder, tries=5):
    """
    Delete a folder and everything in it.
    Windows (and OneDrive) sometimes lock files for a moment,
    so we try several times with a short pause in between.
    Returns True if the folder is gone.
    """
    folder = Path(folder)

    for attempt in range(1, tries + 1):
        if not folder.exists():
            return True

        # Python 3.12 renamed this option from "onerror" to "onexc"
        if sys.version_info >= (3, 12):
            shutil.rmtree(folder, onexc=_clear_readonly_and_retry)
        else:
            shutil.rmtree(folder, onerror=_clear_readonly_and_retry)

        if not folder.exists():
            return True

        time.sleep(attempt)  # wait 1, 2, 3 ... seconds and try again

    return not folder.exists()


def project_folder(project_name):
    """
    Return the folder path for a project, like workspace/calculator.
    Raises ValueError if the name would point outside the workspace.
    """
    workspace = WORKSPACE.resolve()
    folder = (workspace / project_name).resolve()

    # The folder must be INSIDE the workspace, not the workspace itself
    if workspace not in folder.parents:
        raise ValueError(f"Unsafe project name: {project_name}")

    return folder


def save_file(folder, path, code):
    """
    Write one file inside a project folder.
    Raises ValueError if the path tries to escape the folder (like ../evil.py).
    """
    folder = Path(folder).resolve()
    target = (folder / path).resolve()

    if folder not in target.parents:
        raise ValueError(f"Unsafe file path: {path}")

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(code, encoding="utf-8")
    return target


def save_project(project_name, files):
    """
    Save a whole project into workspace/<project_name>/.
    files is a dictionary like {"calc.py": "code...", "main.py": "code..."}.
    If the project folder already exists, it is cleared first,
    so every run starts clean.
    """
    folder = project_folder(project_name)

    if folder.exists():
        removed = remove_folder(folder)
        if not removed:
            # Some file is still locked. Continue anyway: we overwrite
            # the files we need instead of stopping the whole build.
            print(f"Warning: could not fully clear {folder}. Overwriting files instead.")

    folder.mkdir(parents=True, exist_ok=True)

    for path, code in files.items():
        save_file(folder, path, code)

    return folder