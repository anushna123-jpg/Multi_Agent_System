from agents.json_helper import clean_json_text, call_llm_json

# ---- Test 1: works offline, no API call ----
messy_reply = 'Sure! Here is your plan:\n```json\n{"name": "todo", "files": ["todo.py"]}\n```\nHope that helps!'
cleaned = clean_json_text(messy_reply)
print("Test 1 - cleaned text:")
print(cleaned)
print()

# ---- Test 2: asks Gemini for real JSON ----
print("Test 2 - asking Gemini for JSON...")
result = call_llm_json(
    system="You are a software planner.",
    prompt=(
        "Plan a tiny command-line todo app in Python. "
        'Reply with JSON in this shape: '
        '{"description": "one sentence", "files": ["file1.py", "file2.py"]}'
    ),
)

print("Type of result:", type(result))
print("Description:", result["description"])
print("Files:")
for filename in result["files"]:
    print(" -", filename)