import io
import zipfile

from core.export import make_zip_bytes

plan = {
    "project_name": "demo",
    "description": "A demo project",
    "main_file": "calc.py",
}
calc_code = "def add(a, b):\n    return a + b\n"
test_code = "def test_x():\n    assert True\n"

data = make_zip_bytes(plan, {"calc.py": calc_code}, test_code, "test_project.py")

with zipfile.ZipFile(io.BytesIO(data)) as zip_file:
    names = zip_file.namelist()
    readme = zip_file.read("demo/README.md").decode("utf-8")
    code_back = zip_file.read("demo/calc.py").decode("utf-8")

print("Files in the zip:")
for name in names:
    print(" ", name)

print("README first line:", readme.splitlines()[0])
print("calc.py content matches:", code_back == calc_code)
print("Zip test:", "OK" if len(names) == 3 and code_back == calc_code else "FAILED")