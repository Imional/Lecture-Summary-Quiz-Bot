import hashlib
from pathlib import Path

import streamlit as st

import account
import audio
import documents
import history
import flashcards
import result_view
from texts import LANGUAGES, default_language, t

# ===== Settings you can safely change =====
FAST_MODEL = "gemini-3.5-flash-lite"
DETAILED_MODEL = "gemini-3.8-flash"
ALLOW_GUESTS = True          # False = people must log in to use the app
MAX_GUEST_REQUESTS = 5       # guests can make this many requests per visit
ALLOWED_EMAILS = []          # e.g. ["you@gmail.com"]; empty = any account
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


def supabase_is_set_up():
    try:
        return "SUPABASE_URL" in st.secrets
    except FileNotFoundError:
        return False


def check_login():
    """Returns the email, 'local' if login isn't set up, or None for a guest."""
    if not supabase_is_set_up():
        st.sidebar.warning(t("local_mode"))
        return "local"
    account.login_box()
    user = st.session_state.get("user")
    if user is None and not ALLOW_GUESTS:
        st.stop()
    if user and ALLOWED_EMAILS and user not in ALLOWED_EMAILS:
        st.error(t("not_allowed"))
        st.stop()
    return user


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
        st.subheader(t("tutorial_title"))
        st.markdown(t("tutorial_body"))
        forever = st.checkbox(t("dont_show"), key="dont_show") if hide_file else False
        if st.button(t("got_it"), key="got_it"):
            st.session_state.tutorial_closed = True
            if forever and hide_file:
                hide_file.touch()
            st.rerun()


# Page language: starts from the browser's language, and can be changed in the sidebar
account.keep_lang()   # keeps the language choice (shared with account.py)
st.session_state.setdefault("lang", default_language())
st.set_page_config(page_title=t("title"), page_icon="📚")
st.sidebar.selectbox(t("page_language"), LANGUAGES, key="lang")
st.markdown(STYLE, unsafe_allow_html=True)
st.title(t("title"))
st.caption(t("tagline"))
st.warning(t("warning"))
user = check_login()
history.show_sidebar(user)
if user and history.show_item(user):
    st.stop()
show_tutorial(user)

api_key = load_api_key()
if not api_key:
    st.info(t("no_key_info"))
    api_key = st.text_input(t("api_key_label"), type="password", key="api_key_box")

kind = st.radio(t("upload_type"), ["Documents", "Audio"], format_func=t, horizontal=True, key="kind")
is_audio = kind == "Audio"
tool = audio if is_audio else documents
if is_audio:
    uploaded = audio.get_recording()
else:
    uploaded = st.file_uploader(t("upload_material"), type=documents.TYPES, key="document_file")
language = st.radio(
    t("answer_language"), ["English", "Korean", "Japanese"], horizontal=True, key="answer_language",
    format_func=lambda name: {"English": "English", "Korean": "한국어", "Japanese": "日本語"}[name],
)
mode = st.radio(t("speed"), ["Fast", "Detailed"], format_func=t, horizontal=True, key="speed")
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
        st.error(t("could_not_read", error=error))
        st.stop()
    if not material.strip():
        st.warning(t("no_text"))
        st.stop()
    st.caption(t("chars_read", count=len(material)))
    if len(material) > documents.MAX_CHARS:
        st.warning(t("long_file", count=documents.MAX_CHARS))
        material = material[:documents.MAX_CHARS]

    marks = documents.find_marks(uploaded.getvalue(), uploaded.name)
    with st.expander(t("limits_title")):
        st.markdown(t("limits_text"))
    with st.expander(t("marks_found", count=len(marks))):
        if marks:
            st.caption(t("marks_caption"))
            st.dataframe(
                [{t("col_where"): m["page"], t("col_type"): m["kind"],
                  t("col_text"): m["text"], t("col_comment"): m["note"]} for m in marks],
                hide_index=True,
            )
        else:
            st.write(t("no_marks"))
    if marks and st.checkbox(t("focus_label"), value=True, help=t("focus_help"), key="focus"):
        material = documents.add_marks(material, marks)
    if uploaded.name.lower().endswith(".pdf"):
        if len(uploaded.getvalue()) > 15_000_000:
            st.caption(t("pdf_too_large"))
        elif st.checkbox(t("images_label"), help=t("images_help"), key="page_images"):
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

names = list(actions)
if "Quiz" in st.session_state.results:
    names.append("Flashcards")   # flashcards are made from the quiz

choice = None
for column, name in zip(st.columns(len(names)), names):
    if column.button(t(name), type="primary", width="stretch", key=f"run_{name}"):
        choice = name

if choice:
    if not api_key:
        st.warning(t("need_key"))
    elif user is None and st.session_state.get("guest_requests", 0) >= MAX_GUEST_REQUESTS:
        st.warning(t("guest_limit"))
    else:
        try:
            live = st.empty()
            with st.spinner(t("working")):
                if choice == "Flashcards":
                    answer = flashcards.make(api_key, model, st.session_state.results["Quiz"])
                else:
                    answer = tool.ask(api_key, model, actions[choice], material, **extra)
                    if not is_audio:
                        answer = live.write_stream(answer)
            st.session_state.results[choice] = answer
            live.empty()
            if user is None:
                st.session_state.guest_requests = st.session_state.get("guest_requests", 0) + 1
        except Exception as error:
            st.error(t("request_failed", error=error))
        else:
            if user:
                try:
                    st.session_state.item_id = history.save_result(
                        user, st.session_state.get("item_id"), kind, uploaded, choice, answer)
                except Exception as error:
                    st.warning(t("save_failed", error=error))

for name, result in st.session_state.results.items():
    result_view.show_result(name, result, Path(uploaded.name).stem, key=name)
