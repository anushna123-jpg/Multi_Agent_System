import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

# Read the .env file so our program can see the API key
load_dotenv()

# The Gemini model we use. If it ever says "not found" again,
# only this line needs to change.
MODEL_NAME = "gemini-3.5-flash-lite"

# Get the key from the .env file
api_key = os.getenv("GEMINI_API_KEY")

# Stop early with a clear message if the key is missing
if not api_key:
    raise RuntimeError("GEMINI_API_KEY not found. Check your .env file.")

# Create the connection to Gemini (we create it once and reuse it)
client = genai.Client(api_key=api_key)


def call_llm(system, prompt, retries=5):
    """
    Send a message to Gemini and return its reply as text.

    system  = instructions that define the agent's role
              (example: "You are a software planner")
    prompt  = the actual task or question
    retries = how many times to try if the call fails (busy server, limits)
    """
    last_error = None

    for attempt in range(1, retries + 1):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config=types.GenerateContentConfig(system_instruction=system),
            )

            text = response.text

            # Sometimes the model returns nothing; treat that as a failure
            if not text:
                raise ValueError("Gemini returned an empty reply")

            return text

        except Exception as error:
            last_error = error
            print(f"LLM call failed (attempt {attempt} of {retries}): {error}")

            # Wait longer after each failure: 5, 10, 15, 20 seconds
            if attempt < retries:
                wait = 5 * attempt
                print(f"  Waiting {wait} seconds, then trying again ...")
                time.sleep(wait)

    # All attempts failed, so stop with a clear message
    raise RuntimeError(f"LLM failed after {retries} attempts: {last_error}")