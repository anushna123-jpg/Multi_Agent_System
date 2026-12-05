import io
import zipfile

import pytest

import core.workflow as workflow
from agents.debugger import parse_debugger_reply
from agents.developer import check_syntax, clean_code_text, order_files
from agents.json_helper import clean_json_text
from agents.planner import make_safe_name, validate_plan
from core.export import make_zip_bytes
from core.files import project_folder, remove_folder, save_file, save_project
from core.runner import run_pytest, safe_environment
from core.safety import clean_idea, explain_error, scan_code
from core.workflow import summary_line


# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------

@pytest.fixture
def temp_project():
    """Give a test a temporary project name, and delete the folder afterwards."""
    name = "_pytest_tmp_project"
    yield name
    remove_folder(project_folder(name))


def make_plan(name):
    """A small plan used by the workflow tests."""
    return {
        "project_name": name,
        "description": "A module with add(a, b) that returns a + b.",
        "main_file": "calc.py",
        "files": [{"path": "calc.py", "purpose": "The add function"}],
    }


# ---------------------------------------------------------------
# JSON and planner
# ---------------------------------------------------------------

def test_clean_json_removes_fences_and_chatter():
    messy = 'Sure!\n```json\n{"a": 1}\n```\nBye'
    assert clean_json_text(messy) == '{"a": 1}'


def test_make_safe_name():
    assert make_safe_name("My Cool App!!") == "my_cool_app"
    assert make_safe_name("") == "my_project"


def test_validate_plan_filters_bad_files():
    messy = {
        "project_name": "My Cool App!!",
        "description": "demo",
        "main_file": "missing.py",
        "files": [
            {"path": "app.py", "purpose": "main"},
            {"path": "test_app.py", "purpose": "tests, must be removed"},
            {"path": "README.md", "purpose": "docs, must be removed"},
            {"path": "../evil.py", "purpose": "unsafe, must be removed"},
            {"path": "app.py", "purpose": "duplicate, must be removed"},
            "helpers.py",
        ],
    }
    plan = validate_plan(messy)

    assert [f["path"] for f in plan["files"]] == ["app.py", "helpers.py"]
    assert plan["main_file"] == "app.py"      # replaced, because "missing.py" is not a file
    assert plan["project_name"] == "my_cool_app"


def test_validate_plan_rejects_unusable_plans():
    with pytest.raises(ValueError):
        validate_plan({"description": "no files field"})

    with pytest.raises(ValueError):
        validate_plan({"description": "only bad files", "files": ["README.md"]})


# ---------------------------------------------------------------
# Developer and debugger helpers
# ---------------------------------------------------------------

def test_clean_code_text():
    fenced = "Here:\n```python\nprint('hi')\n```\nEnjoy"
    assert clean_code_text(fenced) == "print('hi')"
    assert clean_code_text("x = 1") == "x = 1"


def test_check_syntax():
    assert check_syntax("x = 1 + 2") is None
    assert check_syntax('print("hello"') is not None
    assert check_syntax("") == "The file is empty"


def test_order_files_puts_main_last():
    plan = {
        "main_file": "main.py",
        "files": [
            {"path": "main.py", "purpose": "entry"},
            {"path": "calc.py", "purpose": "logic"},
        ],
    }
    assert [f["path"] for f in order_files(plan)] == ["calc.py", "main.py"]


def test_parse_debugger_reply():
    reply = (
        "WHY: the arguments were reversed.\n"
        "=== FILE: calc.py ===\n"
        "def f():\n"
        "    return 1\n"
        "=== END FILE ==="
    )
    why, changes = parse_debugger_reply(reply)

    assert why == "the arguments were reversed."
    assert changes == {"calc.py": "def f():\n    return 1"}


def test_parse_debugger_reply_without_blocks():
    why, changes = parse_debugger_reply("I could not find the problem.")
    assert changes == {}


# ---------------------------------------------------------------
# Saving files safely
# ---------------------------------------------------------------

def test_save_project_writes_files(temp_project):
    folder = save_project(temp_project, {"a.py": "x = 1\n"})
    assert (folder / "a.py").read_text(encoding="utf-8") == "x = 1\n"


def test_save_project_replaces_old_files(temp_project):
    save_project(temp_project, {"a.py": "x = 1\n"})
    folder = save_project(temp_project, {"b.py": "y = 2\n"})

    assert not (folder / "a.py").exists()
    assert (folder / "b.py").exists()


def test_save_file_blocks_escape(temp_project):
    folder = save_project(temp_project, {"a.py": "x = 1\n"})
    with pytest.raises(ValueError):
        save_file(folder, "../evil.py", "print(1)")


def test_project_folder_blocks_bad_names():
    for bad_name in ("..", "", "../outside"):
        with pytest.raises(ValueError):
            project_folder(bad_name)


# ---------------------------------------------------------------
# Safety module
# ---------------------------------------------------------------

def test_clean_idea():
    assert clean_idea("  build   a \x00 todo\n app  ") == "build a todo app"


def test_clean_idea_rejects_bad_input():
    with pytest.raises(ValueError):
        clean_idea("   ")

    with pytest.raises(ValueError):
        clean_idea("x" * 600)


def test_scan_allows_safe_code():
    safe = (
        "import json\n"
        "from storage import load\n"
        "\n"
        "def f():\n"
        "    return json.dumps([1])\n"
    )
    assert scan_code("snippet.py", safe, {"storage"}) == []


def test_scan_blocks_unsafe_code():
    unsafe = (
        "import subprocess\n"
        "import requests\n"
        "import os\n"
        "os.system('dir')\n"
        "eval('1')\n"
        "x = os.environ\n"
    )
    text = "\n".join(scan_code("snippet.py", unsafe, set()))

    assert "subprocess" in text
    assert "requests" in text
    assert "os.system" in text
    assert "eval" in text
    assert "os.environ" in text


def test_scan_allows_list_remove():
    # A todo app uses list.remove all the time. It must NOT be blocked.
    code = "tasks = [1, 2]\ntasks.remove(1)\n"
    assert scan_code("snippet.py", code, set()) == []


def test_scan_reports_syntax_error():
    issues = scan_code("broken.py", "def (", set())
    assert len(issues) == 1
    assert "syntax error" in issues[0]


def test_explain_error():
    assert "busy" in explain_error(RuntimeError("503 UNAVAILABLE high demand"))
    assert "limit" in explain_error(RuntimeError("429 RESOURCE_EXHAUSTED"))
    assert explain_error(ValueError("boom")) == "boom"


def test_summary_line():
    assert summary_line("F\n1 failed, 2 passed in 0.05s") == "1 failed, 2 passed in 0.05s"
    assert summary_line("") == "(no output)"
    assert summary_line("SAFETY CHECK FAILED. details") == "safety check failed, code not run"


# ---------------------------------------------------------------
# Zip export
# ---------------------------------------------------------------

def test_zip_contents():
    plan = {"project_name": "demo", "description": "A demo", "main_file": "calc.py"}
    data = make_zip_bytes(
        plan, {"calc.py": "x = 1\n"}, "def test_x():\n    pass\n", "test_project.py"
    )

    with zipfile.ZipFile(io.BytesIO(data)) as zip_file:
        names = sorted(zip_file.namelist())

    assert names == ["demo/README.md", "demo/calc.py", "demo/test_project.py"]


# ---------------------------------------------------------------
# The runner (starts a real pytest in a temporary project)
# ---------------------------------------------------------------

def test_safe_environment_hides_secrets(monkeypatch):
    monkeypatch.setenv("MY_SECRET_TOKEN", "abc123")
    monkeypatch.setenv("GEMINI_API_KEY", "abc123")
    env = safe_environment()

    assert "MY_SECRET_TOKEN" not in env
    assert "GEMINI_API_KEY" not in env
    assert "PATH" in env


def test_run_pytest_pass(temp_project):
    folder = save_project(temp_project, {"test_ok.py": "def test_ok():\n    assert 1 + 1 == 2\n"})
    passed, output = run_pytest(folder)

    assert passed is True
    assert "1 passed" in output


def test_run_pytest_fail(temp_project):
    folder = save_project(temp_project, {"test_bad.py": "def test_bad():\n    assert 1 + 1 == 3\n"})
    passed, output = run_pytest(folder)

    assert passed is False
    assert "1 failed" in output


def test_run_pytest_timeout(temp_project):
    folder = save_project(
        temp_project,
        {"test_loop.py": "def test_loop():\n    while True:\n        pass\n"},
    )
    passed, output = run_pytest(folder, timeout=3)

    assert passed is False
    assert "TIMEOUT" in output


# ---------------------------------------------------------------
# The self-healing loop, tested with a FAKE debugger (no AI used)
# ---------------------------------------------------------------

BUGGY_CODE = "def add(a, b):\n    return a - b\n"
FIXED_CODE = "def add(a, b):\n    return a + b\n"
TEST_CODE = "from calc import add\n\n\ndef test_add():\n    assert add(2, 3) == 5\n"


def test_loop_fixes_bug_with_fake_debugger(monkeypatch, temp_project):
    def fake_debugger(plan, files, test_code, test_output):
        return {"calc.py": FIXED_CODE}, "fake fix"

    monkeypatch.setattr(workflow, "run_debugger", fake_debugger)
    monkeypatch.setattr(workflow.time, "sleep", lambda seconds: None)

    result = workflow.verify_and_fix(
        make_plan(temp_project), {"calc.py": BUGGY_CODE}, TEST_CODE,
        log=lambda message: None, max_retries=3,
    )

    assert result["tests_passed"] is True
    assert result["retries"] == 1
    assert result["files"]["calc.py"] == FIXED_CODE


def test_loop_gives_up_after_max_retries(monkeypatch, temp_project):
    def useless_debugger(plan, files, test_code, test_output):
        return {}, ""   # never produces a fix

    monkeypatch.setattr(workflow, "run_debugger", useless_debugger)
    monkeypatch.setattr(workflow.time, "sleep", lambda seconds: None)

    result = workflow.verify_and_fix(
        make_plan(temp_project), {"calc.py": BUGGY_CODE}, TEST_CODE,
        log=lambda message: None, max_retries=2,
    )

    assert result["tests_passed"] is False
    assert result["retries"] == 2          # stopped at the limit, no endless loop


def test_unsafe_code_is_not_run(temp_project):
    unsafe = (
        "import subprocess\n\n\n"
        "def add(a, b):\n"
        "    subprocess.run(['echo', 'hi'])\n"
        "    return a + b\n"
    )
    result = workflow.verify_and_fix(
        make_plan(temp_project), {"calc.py": unsafe}, TEST_CODE,
        log=lambda message: None, max_retries=0,
    )

    assert result["tests_passed"] is False
    assert result["test_output"].startswith("SAFETY CHECK FAILED")