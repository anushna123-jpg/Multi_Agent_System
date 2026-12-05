import json

from agents.llm import call_llm

# These rules get added to every JSON request
JSON_RULES = """
IMPORTANT OUTPUT RULES:
- Reply with valid JSON only.
- Do not write any text before or after the JSON.
- Do not wrap the JSON in markdown code fences.
- Use double quotes for all keys and all strings.
"""


def clean_json_text(text):
    """
    Remove the junk that models often add around JSON:
    markdown fences and extra sentences before or after it.
    """
    text = text.strip()

    # Case 1: the reply starts with ``` (a markdown code fence)
    if text.startswith("```"):
        lines = text.split("\n")

        # Drop the first line (``` or ```json)
        lines = lines[1:]

        # Drop the last line if it is the closing ```
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]

        text = "\n".join(lines).strip()

    # Case 2: there is extra text around the JSON.
    # Keep only what is between the first { and the last }
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start:end + 1]

    return text


def call_llm_json(system, prompt, retries=3):
    """
    Ask Gemini for JSON and return it as a Python dictionary.
    If the reply is not valid JSON, ask again (up to `retries` times).
    """
    full_system = system + "\n" + JSON_RULES
    current_prompt = prompt
    last_error = None

    for attempt in range(1, retries + 1):
        reply = call_llm(full_system, current_prompt)
        cleaned = clean_json_text(reply)

        try:
            # json.loads turns JSON text into a Python dictionary
            return json.loads(cleaned)

        except json.JSONDecodeError as error:
            last_error = error
            print(f"JSON parse failed (attempt {attempt} of {retries}): {error}")

            # Tell the model what went wrong so it can fix it
            current_prompt = (
                prompt
                + "\n\nYour previous reply was not valid JSON. "
                + f"The error was: {error}. "
                + "Reply again with valid JSON only."
            )

    raise RuntimeError(f"Could not get valid JSON after {retries} attempts: {last_error}")