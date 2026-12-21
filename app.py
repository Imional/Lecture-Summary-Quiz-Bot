import hashlib
from pathlib import Path

import streamlit as st

import audio
import documents

# ===== Settings you can safely change =====
FAST_MODEL = "gemini-3.5-flash-lite"
DETAILED_MODEL = "gemini-3.8-flash"
REQUIRE_LOGIN = False        # change to True after setting up Google login
ALLOWED_EMAILS = []          # e.g. ["you@gmail.com"]; empty = any Google account
TITLE = "Lecture Summary & Quiz Bot"
ACCENT = "#4F46E5"           # main button color

# ==========================================

STYLE = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;500;700&display=swap');
h1, h2, h3, p, li, label, button, input, td, th {{
    font-family: 'IBM Plex Sans KR', sans-serif !important;
}}
.block-container {{ max-width: 760px; }}
.stButton button, .stDownloadButton button {{
    min-height: 3rem; border-radius: 10px; font-weight: 700;
}}
.stButton button[kind="primary"] {{
    background: {ACCENT}; border-color: {ACCENT}; color: white;
}}
</style>
"""


def load_api_key():
    """Read the key from .streamlit/secrets.toml, if that file exists."""
    try:
        return st.secrets["GEMINI_API_KEY"]
    except (KeyError, FileNotFoundError):
        return ""


def check_login():
    """Stop here unless an allowed person is signed in. Returns their email."""
    if not REQUIRE_LOGIN:
        return "local"
    if "auth" not in st.secrets:
        st.error("Login is on, but the [auth] settings are missing from secrets.")
        st.stop()
    if not st.user.is_logged_in:
        st.button("Sign up / Log in with Google", type="primary", on_click=st.login)
        st.stop()
    st.sidebar.write(st.user.email)
    st.sidebar.button("Log out", on_click=st.logout)
    if ALLOWED_EMAILS and st.user.email not in ALLOWED_EMAILS:
        st.error("This account is not allowed to use the app.")
        st.stop()
    return st.user.email


def show_tutorial(user):
    # A small file remembers that this user chose to hide the tutorial
    code = hashlib.sha256(user.encode()).hexdigest()[:12]
    hide_file = Path(__file__).with_name(f".hide_tutorial_{code}")
    if hide_file.exists() or st.session_state.get("tutorial_closed"):
        return
    with st.container(border=True):
        st.subheader("How to use")
        st.markdown(
            "1. Choose Documents or Audio. Upload a file, or in Audio mode choose **Record now**.\n"
            "2. Press **Summary**, **Quiz** or **Transcript** (audio only).\n"
            "3. Download anything you want to keep, including your recording."
        )
        forever = st.checkbox("Don't show this again")
        if st.button("Got it"):
            st.session_state.tutorial_closed = True
            if forever:
                hide_file.touch()
            st.rerun()


st.set_page_config(page_title=TITLE, page_icon="📚")
st.markdown(STYLE, unsafe_allow_html=True)
st.title(TITLE)
st.caption("Turn lecture notes and recordings into a summary and practice questions.")
st.warning(
    "AI summaries, quizzes and transcripts can contain mistakes, so check important "
    "details and answers against the actual file. Don't upload private material, "
    "and get permission before recording a lecture."
)
user = check_login()
show_tutorial(user)

api_key = load_api_key()
if not api_key:
    st.info("No saved API key found. Add it to .streamlit/secrets.toml, or paste it below for now.")
    api_key = st.text_input("Gemini API key", type="password")

kind = st.radio("Upload type", ["Documents", "Audio"], horizontal=True)
is_audio = kind == "Audio"
tool = audio if is_audio else documents
if is_audio:
    uploaded = audio.get_recording()
else:
    uploaded = st.file_uploader("Upload lecture material", type=documents.TYPES)
language = st.radio("Answer language", ["English", "Korean", "Japanese"], horizontal=True)
mode = st.radio("Speed", ["Fast", "Detailed"], horizontal=True)
model = FAST_MODEL if mode == "Fast" else DETAILED_MODEL

if not uploaded:
    st.stop()

# Get the material ready
if is_audio:
    st.audio(uploaded)
    material = uploaded
else:
    try:
        material = documents.read_file(uploaded)
    except Exception as error:
        st.error(f"Could not read this file: {error}")
        st.stop()
    if not material.strip():
        st.warning("No text found. This PDF may be scanned images, which this app cannot read.")
        st.stop()
    st.caption(f"{len(material):,} characters read")
    if len(material) > documents.MAX_CHARS:
        st.warning(f"Long file: only the first {documents.MAX_CHARS:,} characters will be used.")
        material = material[:documents.MAX_CHARS]

# Clear old results when a different file is uploaded
if st.session_state.get("file_id") != uploaded.file_id:
    st.session_state.file_id = uploaded.file_id
    st.session_state.results = {}

# Button name -> instruction for Gemini
actions = {
    "Summary": f"{tool.SUMMARY_PROMPT}\nWrite in {language}.",
    "Quiz": f"{tool.QUIZ_PROMPT}\nWrite in {language}.",
}
if is_audio:
    actions["Transcript"] = audio.TRANSCRIPT_PROMPT

choice = None
for column, name in zip(st.columns(len(actions)), actions):
    if column.button(name, type="primary", width="stretch"):
        choice = name

if choice:
    if not api_key:
        st.warning("An API key is needed first.")
    else:
        try:
            live = st.empty()
            with st.spinner("Working... long files take longer."):
                answer = tool.ask(api_key, model, actions[choice], material)
                if not is_audio:
                    answer = live.write_stream(answer)
            st.session_state.results[choice] = answer
            live.empty()
        except Exception as error:
            st.error(f"Gemini request failed: {error}")

for name, result in st.session_state.results.items():
    with st.container(border=True):
        st.subheader(name)
        st.markdown(result)
        st.download_button(f"Download {name.lower()}", result,
                           file_name=f"{name.lower()}.md", key=name)
