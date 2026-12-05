# Multi-Agent Software Team

Describe a small Python app in one sentence. A team of AI agents plans it,
writes the code, writes tests, runs them, and fixes its own bugs.

## How it works

1. **Planner** turns your idea into a validated plan (files and purposes).
2. **Developer** writes each file, checking the syntax of every file.
3. **Tester** writes a pytest file from the project description.
4. **Safety scan** reads the code (without running it) and blocks dangerous
   things such as network access, subprocesses, deleting files, and `eval`.
5. **Runner** executes the tests with a timeout and without your secrets.
6. **Debugger** reads failing test output and patches the code. Steps 4 to 6
   repeat up to the retry limit (default 3).
7. The finished project is saved in `workspace/` and can be downloaded as a zip.

Agents are plain Python functions that call the Gemini API.
No agent framework is used.

## Setup (Windows)

1. Install Python 3.11 or newer.
2. Open a terminal in the project folder and create the virtual environment:

```
py -3.12 -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and paste your free Gemini API key
   (from aistudio.google.com/apikey):

```
GEMINI_API_KEY=your_key_here
```

## Run

Web page:

```
streamlit run app.py
```

Terminal:

```
python main.py "Build a todo CLI app with add, list, done and remove commands using command-line arguments"
```

Tip: ask for apps that use command-line arguments, because they are easy to
test automatically.

## Test the project itself

```
python -m pytest tests -q
```

These tests use no API calls. Always run pytest with the `tests` folder
(the files starting with `test_` in the main folder are manual scripts that
call the real API).

## Project structure

```
Multi_Agent_Team/
├── app.py              # Streamlit web page
├── main.py             # terminal runner
├── agents/             # llm.py, json_helper.py, planner.py, developer.py,
│                       # tester.py, debugger.py
├── core/               # files.py, runner.py, safety.py, workflow.py, export.py
├── tests/              # automatic tests for the engine
└── workspace/          # generated projects appear here
```

## Safety

- Filenames from the AI are validated, and files can only be written inside
  `workspace/`.
- Generated code is scanned before it runs, and runs with a timeout, no
  keyboard input, and no API keys in its environment.
- This is a guardrail, not a sandbox: generated code still runs on your own
  computer. Only run it on a machine you control. For public use, run it in
  Docker or a virtual machine.

## Limitations

- Python standard library apps only, with at most 6 flat files.
- Best for small command-line tools and logic modules.
- Free API tiers have rate limits, so builds may pause or fail when busy.