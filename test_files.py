import os
import stat

from core.files import project_folder, remove_folder, save_project

# Make a project, then lock one of its files as read-only
folder = save_project("_lock_test", {"a.py": "x = 1\n"})
locked_file = folder / "a.py"
os.chmod(locked_file, stat.S_IREAD)
print("Created a read-only file:", locked_file.name)

# Saving the same project again must still work
folder = save_project("_lock_test", {"b.py": "y = 2\n"})
print("Saved again without errors: OK")
print("Old file removed:", not (folder / "a.py").exists())
print("New file exists :", (folder / "b.py").exists())

remove_folder(project_folder("_lock_test"))
print("Cleanup done:", not project_folder("_lock_test").exists())