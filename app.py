import html
import time
import traceback

import streamlit as st

from agents.tester import TEST_FILE_NAME
from core.export import make_zip_bytes
from core.safety import MAX_IDEA_LENGTH, clean_idea
from core.workflow import run_team, summary_line

st.set_page_config(
    page_title="Multi-Agent Software Team",
    page_icon="🛠️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------
# Content
# ---------------------------------------------------------------

# Example ideas shown as buttons. They all ask for command-line arguments,
# because those apps are the easiest for the Tester to check automatically.
EXAMPLES = [
    ("📝 Todo list",
     "Build a todo CLI app with add, list, complete and remove commands "
     "using command-line arguments"),
    ("💰 Expense tracker",
     "Build a command-line expense tracker with add, list and total commands "
     "using command-line arguments"),
    ("📏 Unit converter",
     "Build a command-line unit converter for temperature, length and weight "
     "using command-line arguments"),
    ("🧮 Calculator",
     "Build a command-line calculator with add, subtract, multiply and divide "
     "commands using command-line arguments"),
]

# The five stations of the assembly line:
# (key, icon, name, what they do, their color)
STATIONS = [
    ("planner", "🗺️", "Planner", "Plans the files", "#2F6FED"),
    ("developer", "💻", "Developer", "Writes the code", "#7C4DDB"),
    ("tester", "🔬", "Tester", "Checks it works", "#0891B2"),
    ("debugger", "🔧", "Debugger", "Fixes what broke", "#E8730C"),
    ("done", "📦", "Delivery", "Packs the project", "#1F8A4C"),
]

STATE_TEXT = {
    "wait": "Waiting",
    "run": "Working",
    "ok": "Done",
    "fail": "Needs work",
    "skip": "Not needed",
}

# ---------------------------------------------------------------
# Styling (CSS). Streamlit lets us add our own look with a style block.
# ---------------------------------------------------------------

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Bricolage+Grotesque:opsz,wght@12..96,500..800&display=swap');
:root{--ink:#10213A;--muted:#5B6B82;--line:#D5DDE8;--paper:#FFFFFF;--bad:#C0392B;--good:#1F8A4C;}
.stApp{font-family:'Atkinson Hyperlegible',system-ui,sans-serif;}
.block-container{max-width:1000px;padding-top:2.5rem;padding-bottom:4rem;}
#MainMenu,footer{visibility:hidden;}
header[data-testid="stHeader"]{background:transparent;}
.stMarkdown h1.hero-title{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-weight:800;font-size:clamp(2rem,5vw,3.2rem);line-height:1.05;letter-spacing:-0.02em;margin:0 0 .7rem;padding:0;color:var(--ink);}
.hero-sub{font-size:1.1rem;color:var(--muted);max-width:60ch;margin:0 0 1.2rem;line-height:1.5;}
.section-title{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-weight:700;font-size:1.35rem;margin:1.8rem 0 .25rem;color:var(--ink);}
.section-sub{color:var(--muted);margin:0 0 .7rem;}
.side-title{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-weight:700;font-size:1.15rem;margin:.2rem 0 .4rem;color:var(--ink);}
.stButton > button,.stDownloadButton > button{border-radius:10px;font-weight:700;padding:.55rem 1rem;}
.stTextArea textarea{font-size:1.05rem;line-height:1.5;}
.stTextArea [data-baseweb="textarea"]{border-radius:12px;}
.pipeline{display:grid;grid-template-columns:repeat(5,1fr);margin:.4rem 0 1.4rem;}
.stage{position:relative;text-align:center;padding:0 6px;}
.stage::after{content:"";position:absolute;top:35px;left:calc(50% + 34px);width:calc(100% - 68px);height:3px;border-radius:2px;background:var(--line);}
.stage:last-child::after{display:none;}
.stage-ok::after{background:var(--c);}
.badge{width:56px;height:56px;border-radius:50%;margin:8px auto 10px;display:flex;align-items:center;justify-content:center;font-size:1.6rem;background:var(--paper);border:2px solid var(--line);position:relative;z-index:1;}
.stage-run .badge,.stage-ok .badge{background:var(--c);border-color:var(--c);}
.stage-fail .badge{background:var(--bad);border-color:var(--bad);}
.stage-name{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-weight:700;font-size:1.05rem;color:var(--ink);}
.stage-task{font-size:.9rem;color:var(--muted);margin-top:2px;}
.stage-state{font-size:.9rem;font-weight:700;margin-top:6px;color:var(--muted);}
.stage-run .stage-state,.stage-ok .stage-state{color:var(--ink);}
.stage-fail .stage-state{color:var(--bad);}
.stage-wait .stage-name,.stage-wait .stage-task{opacity:.6;}
.stage-skip{opacity:.55;}
.stage-skip .badge{border-style:dashed;}
.stage-run .badge{animation:ring 1.6s ease-out infinite;}
@keyframes ring{0%{box-shadow:0 0 0 0 var(--c);}100%{box-shadow:0 0 0 16px transparent;}}
@media (prefers-reduced-motion:reduce){.stage-run .badge{animation:none;}}
.banner{display:flex;gap:14px;align-items:flex-start;background:var(--paper);border:1px solid var(--line);border-left-width:6px;border-radius:12px;padding:1rem 1.2rem;margin:.6rem 0 1rem;}
.banner-ok{border-left-color:var(--good);}
.banner-fail{border-left-color:var(--bad);}
.banner-icon{font-size:1.5rem;line-height:1.2;}
.banner-title{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-weight:700;font-size:1.2rem;color:var(--ink);}
.banner-sub{color:var(--muted);margin-top:2px;}
.project-name{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-weight:700;font-size:1.6rem;color:var(--ink);margin:1.2rem 0 .1rem;}
.project-desc{color:var(--muted);max-width:70ch;margin-bottom:.8rem;line-height:1.5;}
.strip{display:grid;grid-template-columns:repeat(4,1fr);background:var(--paper);border:1px solid var(--line);border-radius:12px;margin:1rem 0 1.2rem;overflow:hidden;}
.strip-item{padding:.9rem 1.1rem;border-left:1px solid var(--line);}
.strip-item:first-child{border-left:none;}
.strip-label{color:var(--muted);font-size:.9rem;}
.strip-value{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-weight:700;font-size:1.6rem;color:var(--ink);line-height:1.25;}
@media (max-width:720px){
.pipeline{grid-template-columns:1fr;gap:8px;}
.stage{display:grid;grid-template-columns:56px 1fr;column-gap:14px;text-align:left;align-items:center;padding:4px 0;}
.stage::after{display:none;}
.badge{margin:0;grid-row:1 / span 3;}
.stage-name,.stage-task,.stage-state{grid-column:2;margin-top:0;}
.strip{grid-template-columns:repeat(2,1fr);}
.strip-item:nth-child(3){border-left:none;}
}
</style>
"""

# ---------------------------------------------------------------
# Small helper functions
# ---------------------------------------------------------------


def esc(value):
    """Make text safe to place inside HTML."""
    return html.escape(str(value))


def new_stages():
    """Every worker starts in the 'waiting' state."""
    return {station[0]: "wait" for station in STATIONS}


def update_stages(message, stages):
    """
    Read one log line from the team and update the assembly line.
    The team already prints messages like 'Writing calc.py ...',
    so we only need to listen to them.
    """
    text = message.strip()

    if text.startswith("Planner:"):
        stages["planner"] = "run"

    elif text.startswith("Plan ready"):
        stages["planner"] = "ok"

    elif text.startswith("Writing "):
        stages["planner"] = "ok"
        stages["developer"] = "run"

    elif text.startswith("Tester: writing") or text.startswith("Tester: running"):
        stages["planner"] = "ok"
        stages["developer"] = "ok"
        stages["tester"] = "run"

    elif text.startswith("Tests FAILED"):
        stages["tester"] = "fail"
        stages["debugger"] = "run"

    elif text.startswith("Debugger changed"):
        stages["debugger"] = "ok"
        stages["tester"] = "run"

    elif text.startswith("Tests PASSED"):
        stages["tester"] = "ok"
        if stages["debugger"] == "wait":
            stages["debugger"] = "skip"
        stages["done"] = "ok"

    elif text.startswith("Tests still failing"):
        stages["tester"] = "fail"
        if stages["debugger"] == "run":
            stages["debugger"] = "fail"
        elif stages["debugger"] == "wait":
            stages["debugger"] = "skip"
        stages["done"] = "fail"


def pipeline_html(stages):
    """Draw the five stations as one line of HTML."""
    parts = []
    for key, icon, name, task, color in STATIONS:
        state = stages[key]
        parts.append(
            f'<div class="stage stage-{state}" style="--c:{color}">'
            f'<div class="badge">{icon}</div>'
            f'<div class="stage-name">{name}</div>'
            f'<div class="stage-task">{task}</div>'
            f'<div class="stage-state">{STATE_TEXT[state]}</div>'
            f'</div>'
        )
    return '<div class="pipeline">' + "".join(parts) + "</div>"


def strip_html(items):
    """A row of 4 numbers, like 'Files written: 2'."""
    cells = "".join(
        f'<div class="strip-item"><div class="strip-label">{esc(label)}</div>'
        f'<div class="strip-value">{esc(value)}</div></div>'
        for label, value in items
    )
    return '<div class="strip">' + cells + "</div>"


def set_idea(text):
    """Called when an example button is clicked: put its text in the box."""
    st.session_state["idea"] = text


def reset_build():
    """Called by 'Start over': clear the previous result."""
    st.session_state["result"] = None
    st.session_state["stages"] = new_stages()
    st.session_state["log_lines"] = []


# ---------------------------------------------------------------
# Running the team
# ---------------------------------------------------------------


def run_build(idea_text, retries, pipeline_slot):
    """Run the whole team and update the assembly line live."""
    started = time.time()
    stages = new_stages()
    st.session_state["stages"] = stages
    log_lines = []
    result = None
    error_message = None

    with st.expander("Live agent log", expanded=True):
        log_box = st.empty()
        log_box.code("Starting the team ...", language=None)

        def log(message):
            """The team calls this every time it has news."""
            seconds = int(time.time() - started)
            log_lines.append(f"[{seconds:>3}s] {message}")
            update_stages(message, stages)
            pipeline_slot.markdown(pipeline_html(stages), unsafe_allow_html=True)
            log_box.code("\n".join(log_lines), language=None)

        try:
            result = run_team(idea_text, log=log, max_retries=retries)
        except Exception as error:
            error_message = f"{type(error).__name__}: {error}"
            print("BUILD ERROR:")
            traceback.print_exc()
            for key in stages:
                if stages[key] == "run":
                    stages[key] = "fail"
            pipeline_slot.markdown(pipeline_html(stages), unsafe_allow_html=True)

    st.session_state["log_lines"] = log_lines

    if error_message:
        st.error(error_message)
        st.caption(
            "Wait a minute, then press Build my app again. "
            "A busy server or the free API limit is the usual cause."
        )
        return

    # Success: build the zip once, and also keep a copy on disk
    result["seconds"] = int(time.time() - started)
    zip_bytes = make_zip_bytes(
        result["plan"], result["files"], result["test_code"], TEST_FILE_NAME
    )
    result["zip_bytes"] = zip_bytes
    result["zip_path"] = ""
    try:
        zip_path = result["folder"].parent / (result["plan"]["project_name"] + ".zip")
        zip_path.write_bytes(zip_bytes)
        result["zip_path"] = str(zip_path)
    except OSError:
        pass  # the download button still works without the backup copy

    st.session_state["result"] = result


# ---------------------------------------------------------------
# Showing the result
# ---------------------------------------------------------------


def show_result(result):
    plan = result["plan"]
    name = plan["project_name"]
    passed = result["tests_passed"]
    retries = result["retries"]
    summary = summary_line(result["test_output"])

    # ---- Banner ----
    if passed:
        if retries == 0:
            detail = "Passed on the first try. " + summary
        elif retries == 1:
            detail = "The Debugger fixed it in 1 attempt. " + summary
        else:
            detail = f"The Debugger fixed it in {retries} attempts. " + summary
        kind, icon, title = "ok", "✅", "Your app is ready and all tests pass"
    else:
        detail = summary + ". AI output varies, so building again often fixes this."
        kind, icon, title = "fail", "⚠️", "The code is written, but some tests still fail"

    st.markdown(
        f'<div class="banner banner-{kind}"><div class="banner-icon">{icon}</div>'
        f'<div><div class="banner-title">{esc(title)}</div>'
        f'<div class="banner-sub">{esc(detail)}</div></div></div>',
        unsafe_allow_html=True,
    )

    # ---- Project name and description ----
    description = esc(plan["description"])
    st.markdown(
        f'<div class="project-name">{esc(name)}</div>'
        f'<div class="project-desc">{description}</div>',
        unsafe_allow_html=True,
    )

    # ---- Numbers ----
    st.markdown(
        strip_html([
            ("Tests", "Passed" if passed else "Failing"),
            ("Files written", len(result["files"])),
            ("Fix attempts used", retries),
            ("Build time", f"{result['seconds']} s"),
        ]),
        unsafe_allow_html=True,
    )

    # ---- Buttons ----
    col_download, col_again = st.columns([2, 1])
    col_download.download_button(
        "Download project (.zip)",
        data=result["zip_bytes"],
        file_name=name + ".zip",
        mime="application/zip",
        type="primary",
        width="stretch",
    )
    col_again.button("Start over", on_click=reset_build, width="stretch")

    if result.get("zip_path"):
        st.caption("A backup copy of the zip is also saved on this computer: " + result["zip_path"])

    # ---- Tabs ----
    all_files = dict(result["files"])
    all_files[TEST_FILE_NAME] = result["test_code"]

    # Order: main file first, then the other files, then the tests last
    others = [p for p in result["files"] if p != plan["main_file"]]
    wanted = [plan["main_file"]] + others + [TEST_FILE_NAME]
    order = [n for n in wanted if n in all_files]

    tab_code, tab_tests, tab_run, tab_log = st.tabs(
        ["Code", "Test results", "How to run it", "Agent log"]
    )

    with tab_code:
        file_tabs = st.tabs(order)
        for tab, filename in zip(file_tabs, order):
            with tab:
                st.code(all_files[filename], language="python", line_numbers=True)

    with tab_tests:
        st.code(result["test_output"], language=None)

    with tab_run:
        run_command = f"python workspace\\{name}\\{plan['main_file']}"
        test_command = f"python -m pytest workspace\\{name} -q"
        st.write("Run the app from your project folder:")
        st.code(run_command, language="bash")
        st.write("Run its tests:")
        st.code(test_command, language="bash")
        st.write(
            "Using the downloaded zip instead? Right-click it, choose Extract All, "
            "open a terminal inside the extracted folder, and run:"
        )
        st.code(f"python {plan['main_file']}", language="bash")
        st.caption("If the app needs arguments, it prints a usage message that shows them.")

    with tab_log:
        st.code("\n".join(st.session_state["log_lines"]), language=None)


# ---------------------------------------------------------------
# The page
# ---------------------------------------------------------------

st.markdown(CSS, unsafe_allow_html=True)

# Remember things between clicks
st.session_state.setdefault("idea", EXAMPLES[0][1])
st.session_state.setdefault("retries", 3)
st.session_state.setdefault("stages", new_stages())
st.session_state.setdefault("result", None)
st.session_state.setdefault("log_lines", [])

# ---- Sidebar ----
with st.sidebar:
    st.markdown('<div class="side-title">Settings</div>', unsafe_allow_html=True)
    st.slider(
        "Fix attempts",
        0,
        5,
        key="retries",
        help="How many times the Debugger may try to fix failing tests.",
    )

    st.markdown('<div class="side-title">Tips for better results</div>', unsafe_allow_html=True)
    st.markdown(
        "- Ask for a command-line app and say **using command-line arguments**.\n"
        "- Keep it small: one app with a few commands.\n"
        "- If a build fails, build again. AI output varies.\n"
        "- If you see a busy or limit message, wait a minute."
    )

    st.markdown('<div class="side-title">About</div>', unsafe_allow_html=True)
    st.caption(
        "Five AI workers share one job. The code is scanned for risky actions "
        "before it runs, and it runs without your API key."
    )

# ---- Hero ----
st.markdown(
    '<h1 class="hero-title">Describe an app.<br>A team of AI workers builds it.</h1>'
    '<div class="hero-sub">They plan it, write the code, test it, and fix their own '
    'mistakes. You get a working project to download.</div>',
    unsafe_allow_html=True,
)

# ---- Input ----
st.markdown('<div class="section-title">What should the team build?</div>', unsafe_allow_html=True)
st.markdown('<div class="section-sub">Pick an example, or type your own idea.</div>', unsafe_allow_html=True)

example_columns = st.columns(len(EXAMPLES))
for index, (column, example) in enumerate(zip(example_columns, EXAMPLES)):
    label, text = example
    column.button(label, key=f"example_{index}", on_click=set_idea, args=(text,), width="stretch")

st.text_area(
    "Your app idea",
    key="idea",
    height=110,
    max_chars=MAX_IDEA_LENGTH,
    label_visibility="collapsed",
    placeholder="Example: Build a todo CLI app with add, list and remove commands using command-line arguments",
)

build_clicked = st.button("Build my app", type="primary", width="stretch")
st.caption("A build takes about 1 to 3 minutes. Keep this tab open while the team works.")

# ---- The assembly line ----
st.markdown('<div class="section-title">The assembly line</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="section-sub">Each worker takes a turn. The one with the pulsing ring is working right now.</div>',
    unsafe_allow_html=True,
)
pipeline_slot = st.empty()
pipeline_slot.markdown(pipeline_html(st.session_state["stages"]), unsafe_allow_html=True)

# ---- Build ----
if build_clicked:
    st.session_state["result"] = None
    st.session_state["log_lines"] = []
    st.session_state["stages"] = new_stages()
    pipeline_slot.markdown(pipeline_html(st.session_state["stages"]), unsafe_allow_html=True)

    try:
        idea_text = clean_idea(st.session_state["idea"])
    except ValueError as error:
        st.warning(str(error))
    else:
        run_build(idea_text, st.session_state["retries"], pipeline_slot)

# ---- Result (stays on screen between clicks) ----
if st.session_state["result"]:
    st.markdown('<div class="section-title">Your project</div>', unsafe_allow_html=True)
    show_result(st.session_state["result"])

st.caption(
    "Generated code is scanned for risky actions, then runs on this computer. "
    "Use this for demos on your own machine."
)