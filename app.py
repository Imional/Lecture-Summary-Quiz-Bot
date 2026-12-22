import hashlib
from pathlib import Path

import streamlit as st

import audio
import documents
import history

# ===== Settings you can safely change =====
FAST_MODEL = "gemini-3.5-flash-lite"
DETAILED_MODEL = "gemini-3.8-flash"
ALLOW_GUESTS = True          # False = people must log in to use the app
MAX_GUEST_REQUESTS = 5       # guests can make this many requests per visit
ALLOWED_EMAILS = [""]          # e.g. ["you@gmail.com"]; empty = any Google account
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


def auth_is_set_up():
    try:
        return "auth" in st.secrets
    except FileNotFoundError:
        return False


def check_login():
    """Returns the email, 'local' if login isn't set up, or None for a guest."""
    if not auth_is_set_up():
        return "local"
    if not st.user.is_logged_in:
        if not ALLOW_GUESTS:
            st.button("Sign up / Log in with Google", type="primary", on_click=st.login)
            st.stop()
        return None
    st.sidebar.write(st.user.email)
    st.sidebar.button("Log out", on_click=st.logout)
    if ALLOWED_EMAILS and st.user.email not in ALLOWED_EMAILS:
        st.error("This account is not allowed to use the app.")
        st.stop()
    return st.user.email


def show_tutorial(user):
    # A small file remembers that a logged-in user chose to hide the tutorial.
    # Guests are only remembered until they close the page.
    hide_file = None
    if user:
        code = hashlib.sha256(user.encode()).hexdigest()[:12]
        hide_file = Path(__file__).with_name(f".hide_tutorial_{code}")
    if (hide_file and hide_file.exists()) or st.session_state.get("tutorial_closed"):
        return
    with st.container(border=True):
        st.subheader("How to use")
        st.markdown(
            "1. Choose Documents or Audio. Upload a file, or in Audio mode choose **Record now**.\n"
            "2. Press **Summary**, **Quiz** or **Transcript** (audio only).\n"
            "3. Download anything you want to keep, including your recording.\n"
            "4. Log in to keep a history of your uploads and results. Guests are not saved."
        )
        forever = st.checkbox("Don't show this again") if hide_file else False
        if st.button("Got it"):
            st.session_state.tutorial_closed = True
            if forever and hide_file:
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
history.show_sidebar(user)
if user and history.show_item(user):
    st.stop()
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
extra = {}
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

    marks = documents.find_marks(uploaded.getvalue(), uploaded.name)
    with st.expander("How marked-part detection works, and its limits"):
        st.markdown(documents.LIMITS_TEXT)
    with st.expander(f"Marked parts found: {len(marks)}"):
        if marks:
            st.caption("Found automatically. This may be incomplete or include design "
                       "elements, so please check it.")
            st.dataframe(
                [{"Where": m["page"], "Type": m["kind"], "Text": m["text"], "Comment": m["note"]}
                 for m in marks],
                hide_index=True,
            )
        else:
            st.write("No highlights, underlines or colored text were found.")
    if marks and st.checkbox("Focus on marked parts", value=True, help=documents.FOCUS_HELP):
        material = documents.add_marks(material, marks)
    if uploaded.name.lower().endswith(".pdf"):
        if len(uploaded.getvalue()) > 15_000_000:
            st.caption("This PDF is too large for page-image reading (limit 15 MB).")
        elif st.checkbox("Also let Gemini look at the page images (slower)", help=documents.IMAGES_HELP):
            extra = {"pdf_bytes": uploaded.getvalue()}

# Clear old results when a different file is uploaded
if st.session_state.get("file_id") != uploaded.file_id:
    st.session_state.file_id = uploaded.file_id
    st.session_state.results = {}
    st.session_state.item_id = None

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
    elif user is None and st.session_state.get("guest_requests", 0) >= MAX_GUEST_REQUESTS:
        st.warning("Guest limit reached. Please log in to keep going.")
    else:
        try:
            live = st.empty()
            with st.spinner("Working... long files take longer."):
                answer = tool.ask(api_key, model, actions[choice], material, **extra)
                if not is_audio:
                    answer = live.write_stream(answer)
            st.session_state.results[choice] = answer
            live.empty()
            if user is None:
                st.session_state.guest_requests = st.session_state.get("guest_requests", 0) + 1
        except Exception as error:
            st.error(f"Gemini request failed: {error}")
        else:
            if user:
                try:
                    st.session_state.item_id = history.save_result(
                        user, st.session_state.get("item_id"), kind, uploaded, choice, answer)
                except Exception as error:
                    st.warning(f"The result could not be saved to your history: {error}")

for name, result in st.session_state.results.items():
    with st.container(border=True):
        st.subheader(name)
        st.markdown(result)
        st.download_button(f"Download {name.lower()}", result,
                           file_name=f"{name.lower()}.md", key=name)
