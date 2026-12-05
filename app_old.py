import time
import traceback

import streamlit as st

from agents.tester import TEST_FILE_NAME
from core.export import make_zip_bytes
from core.workflow import run_team, summary_line

MAX_IDEA_LENGTH = 500

EXAMPLE_IDEA = (
    "Build a todo CLI app with add, list, done and remove commands "
    "using command-line arguments"
)

st.set_page_config(page_title="Multi-Agent Software Team", page_icon="🤖")

st.title("Multi-Agent Software Team")
st.write(
    "Describe a small Python app. A team of AI agents will plan it, "
    "write the code, test it, and fix its own bugs."
)

# ---- Inputs ----
idea = st.text_area(
    "What should the team build?",
    value=EXAMPLE_IDEA,
    height=100,
    max_chars=MAX_IDEA_LENGTH,
    help="Tip: add 'using command-line arguments' so the app can be tested automatically.",
)

retries = st.slider("Max Debugger attempts", min_value=0, max_value=5, value=3)

build_clicked = st.button("Build it", type="primary")

# True only in the run where a build just finished
just_ran = False

# ---- Run the team when the button is clicked ----
if build_clicked:
    # Throw away the previous build
    st.session_state.pop("result", None)
    st.session_state.pop("log_lines", None)

    if not idea.strip():
        st.warning("Please describe the app first.")
    else:
        started = time.time()
        log_lines = []
        result = None
        error_message = None

        with st.status(
            "The team is working. This takes 1 to 3 minutes ...", expanded=True
        ) as status:
            log_box = st.empty()

            def log(message):
                """Add a line to the live log shown on the page."""
                elapsed = int(time.time() - started)
                log_lines.append(f"[{elapsed:>3}s] {message}")
                log_box.code("\n".join(log_lines), language=None)

            try:
                result = run_team(idea.strip(), log=log, max_retries=retries)
            except Exception as error:
                # Save the message, and also print the full details in the terminal
                error_message = f"{type(error).__name__}: {error}"
                print("BUILD ERROR:")
                traceback.print_exc()
                status.update(
                    label="The team stopped because of an error",
                    state="error",
                    expanded=True,
                )
            else:
                status.update(label="The team finished", state="complete", expanded=True)

        # Show the error OUTSIDE the status box so it is always visible
        if error_message:
            st.error(error_message)
            st.caption(
                "Tip: wait 1 to 2 minutes and click Build it again. "
                "Free API limits or a busy server are the usual causes."
            )

        if result is not None:
            result["seconds"] = int(time.time() - started)
            st.session_state["result"] = result
            st.session_state["log_lines"] = log_lines
            just_ran = True

# ---- Show the result (it stays on screen between clicks) ----
result = st.session_state.get("result")

if result:
    plan = result["plan"]

    # The live log is already visible in the run that just finished.
    # In later runs, keep it available in a collapsed box.
    if not just_ran:
        with st.expander("Agent log"):
            st.code("\n".join(st.session_state.get("log_lines", [])), language=None)

    st.divider()
    st.subheader("Result: " + plan["project_name"])

    # ---- Pass / fail badge ----
    summary = summary_line(result["test_output"])
    if result["tests_passed"]:
        st.markdown(":green-badge[✅ TESTS PASSED]")
        st.success(f"All tests passed: {summary}")
    else:
        st.markdown(":red-badge[❌ TESTS FAILING]")
        st.error(f"Tests are still failing: {summary}")

    col1, col2, col3 = st.columns(3)
    col1.metric("Files written", len(result["files"]))
    col2.metric("Debugger attempts", result["retries"])
    col3.metric("Time", f"{result['seconds']} s")

    st.write(plan["description"])

    # ---- File viewer: one tab per file ----
    st.subheader("Generated code")

    all_files = dict(result["files"])
    all_files[TEST_FILE_NAME] = result["test_code"]

    # Order: main file first, then the other source files, then the tests last
    other_files = [p for p in result["files"] if p != plan["main_file"]]
    order = [plan["main_file"]] + other_files + [TEST_FILE_NAME]
    order = [name for name in order if name in all_files]

    tabs = st.tabs(order)
    for tab, name in zip(tabs, order):
        with tab:
            st.code(all_files[name], language="python", line_numbers=True)

    # ---- Download button ----
    zip_bytes = make_zip_bytes(plan, result["files"], result["test_code"], TEST_FILE_NAME)
    st.download_button(
        "Download project (.zip)",
        data=zip_bytes,
        file_name=plan["project_name"] + ".zip",
        mime="application/zip",
        type="primary",
    )

    # ---- Where it was saved and how to run it ----
    st.write("Saved on this computer in:")
    st.code(str(result["folder"]), language=None)

    st.write("Run the app:")
    run_command = f"python workspace\\{plan['project_name']}\\{plan['main_file']}"
    st.code(run_command, language="bash")

    with st.expander("Test output"):
        st.code(result["test_output"], language=None)