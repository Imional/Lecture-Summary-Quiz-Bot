import hashlib
from pathlib import Path

import pymupdf
import streamlit as st
from google import genai
from google.genai import types

# ===== Settings you can safely change =====
FAST_MODEL = "gemini-3.5-flash-lite"
DETAILED_MODEL = "gemini-3.8-flash"
MAX_CHARS = 100_000          # longer files are cut here to save time
REQUIRE_LOGIN = True        # change to True after setting up Google login
ALLOWED_EMAILS = [imional1023@gmail.com, minahabin@gmail.com]          # e.g. ["you@gmail.com"]; empty = any Google account
TITLE = "Lecture Summary & Quiz Bot"
ACCENT = "#4F46E5"           # main button color

SUMMARY_PROMPT = (
    "Summarize the key concepts of the lecture material below for a university "
    "student majoring in the subject. Use clear Markdown headings and bullet points."
)
QUIZ_PROMPT = (
    "Based on the lecture material below, write 5 likely exam questions "
    "(3 multiple choice, 2 short answer). Put all answers and explanations at the bottom."
)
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
            "1. Upload a PDF or Markdown file.\n"
            "2. Press **Summarize** or **Make a quiz**.\n"
            "3. Download the result if you want to keep it."
        )
        forever = st.checkbox("Don't show this again")
        if st.button("Got it"):
            st.session_state.tutorial_closed = True
            if forever:
                hide_file.touch()
            st.rerun()


def read_file(uploaded):
    """Turn an uploaded PDF or Markdown file into plain text."""
    data = uploaded.getvalue()
    if uploaded.name.lower().endswith(".md"):
        return data.decode("utf-8-sig", errors="replace")
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        return "\n".join(page.get_text() for page in doc)


def ask_gemini(api_key, model, instruction, material, language):
    """Send the text to Gemini and give back the answer piece by piece."""
    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=120_000))
    stream = client.models.generate_content_stream(
        model=model,
        contents=f"{instruction}\nWrite in {language}.\n\n--- MATERIAL ---\n{material}",
        config=types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(thinking_level="low")
        ),
    )
    for chunk in stream:
        if chunk.text:
            yield chunk.text


st.set_page_config(page_title=TITLE, page_icon="📚")
st.markdown(STYLE, unsafe_allow_html=True)
st.title(TITLE)
st.caption("Turn lecture notes into a summary and practice questions.")
user = check_login()
show_tutorial(user)

api_key = load_api_key()
if not api_key:
    st.info("No saved API key found. Add it to .streamlit/secrets.toml, or paste it below for now.")
    api_key = st.text_input("Gemini API key", type="password")

uploaded = st.file_uploader("Upload lecture material", type=["pdf", "md"])
language = st.radio("Answer language", ["English", "Korean", "Japanese"], horizontal=True)
mode = st.radio("Speed", ["Fast", "Detailed"], horizontal=True)
model = FAST_MODEL if mode == "Fast" else DETAILED_MODEL

if uploaded:
    try:
        text = read_file(uploaded)
    except Exception as error:
        st.error(f"Could not read this file: {error}")
        st.stop()

    if not text.strip():
        st.warning("No text found. This PDF may be scanned images, which this app cannot read.")
        st.stop()

    st.caption(f"{len(text):,} characters read")
    if len(text) > MAX_CHARS:
        st.warning(f"Long file: only the first {MAX_CHARS:,} characters will be used.")
        text = text[:MAX_CHARS]

    # Clear old results when a different file is uploaded
    if st.session_state.get("file_id") != uploaded.file_id:
        st.session_state.file_id = uploaded.file_id
        st.session_state.results = {}

    left, right = st.columns(2)
    choice = None
    if left.button("📝 Summarize", type="primary", width="stretch"):
        choice = ("summary", SUMMARY_PROMPT)
    if right.button("❓ Make a quiz", type="primary", width="stretch"):
        choice = ("quiz", QUIZ_PROMPT)

    if choice:
        name, prompt = choice
        if not api_key:
            st.warning("An API key is needed first.")
        else:
            try:
                live = st.empty()
                with st.spinner("Writing..."):
                    answer = live.write_stream(ask_gemini(api_key, model, prompt, text, language))
                st.session_state.results[name] = answer
                live.empty()
            except Exception as error:
                st.error(f"Gemini request failed: {error}")

    for name, result in st.session_state.results.items():
        with st.container(border=True):
            st.subheader(name.title())
            st.markdown(result)
            st.download_button(f"⬇️ Download {name}", result, file_name=f"{name}.md", key=name)