from agents.debugger import parse_debugger_reply
from core.workflow import verify_and_fix

FENCE = "`" * 3  # three backticks, built this way to keep this file simple

# ---- Test 1: parsing the Debugger's reply format (offline) ----
sample_reply = (
    "WHY: subtract had its arguments reversed.\n"
    "=== FILE: calc.py ===\n"
    + FENCE + "python\n"
    "def subtract(a, b):\n"
    "    return a - b\n"
    + FENCE + "\n"
    "=== END FILE ==="
)

why, changes = parse_debugger_reply(sample_reply)
print("Test 1 - parse_debugger_reply (offline):")
print("why   :", why)
print("files :", list(changes))
print("code  :")
print(changes["calc.py"])
print()

# ---- Test 2: the self-healing demo ----
# A calculator with THREE planted bugs:
#   subtract has its arguments reversed
#   multiply adds instead of multiplying
#   divide does not raise ValueError for zero
BUGGY_CALC = '''def add(a, b):
    return a + b


def subtract(a, b):
    return b - a


def multiply(a, b):
    return a + b


def divide(a, b):
    return a / b
'''

# Hand-written tests, so this demo does not depend on the Tester agent
TESTS = '''import pytest
from calc import add, subtract, multiply, divide


def test_add():
    assert add(2, 3) == 5


def test_subtract():
    assert subtract(5, 3) == 2


def test_multiply():
    assert multiply(4, 3) == 12


def test_divide():
    assert divide(10, 4) == 2.5


def test_divide_by_zero():
    with pytest.raises(ValueError):
        divide(1, 0)
'''

plan = {
    "project_name": "buggy_calc",
    "description": (
        "A calculator module with functions add, subtract, multiply and "
        "divide. divide raises ValueError when dividing by zero."
    ),
    "main_file": "calc.py",
    "files": [{"path": "calc.py", "purpose": "Calculator functions"}],
}

print("Test 2 - self-healing demo (3 bugs planted in calc.py)")
result = verify_and_fix(plan, {"calc.py": BUGGY_CALC}, TESTS, log=print, max_retries=3)

print()
print("RESULT:", "PASSED" if result["tests_passed"] else "FAILED")
print("Debugger attempts used:", result["retries"])
print("Did the Debugger change the test file?", result["test_code"] != TESTS)
print()
print("--- calc.py after fixing ---")
print(result["files"]["calc.py"])