import os
from dotenv import load_dotenv

# Load the variables from the .env file into our program
load_dotenv()

# Check 1: can we import the libraries?
from google import genai
import pytest
import streamlit

print("Libraries imported: OK")

# Check 2: did the API key load?
key = os.getenv("GEMINI_API_KEY")

if not key or key == "paste_your_real_key_here":
    print("API key: MISSING - open the .env file and paste your real key")
else:
    # Show only the first 4 characters so the key stays secret
    print("API key loaded: OK (starts with " + key[:4] + "...)")

print("Setup check finished.")