"""Everything about recordings."""
import tempfile
import time
from pathlib import Path

import streamlit as st

from texts import t
from google import genai
from google.genai import types

MIME_TYPES = {
    ".mp3": "audio/mp3", ".m4a": "audio/m4a", ".wav": "audio/wav",
    ".aac": "audio/aac", ".ogg": "audio/ogg", ".flac": "audio/flac",
}
TYPES = [ending[1:] for ending in MIME_TYPES]

SUMMARY_PROMPT = (
    "Summarize the key concepts of this lecture recording for a university student. "
    "Use Markdown headings and bullet points. Do not add anything that was not said. "
    "If a part is unclear, say so."
)
QUIZ_PROMPT = (
    "Based only on this lecture recording, write 5 likely exam questions "
    "(3 multiple choice, 2 short answer). Put all answers and explanations at the bottom."
)
TRANSCRIPT_PROMPT = (
    "Transcribe this recording word for word in the language spoken. Do not translate "
    "or summarize. Start a new paragraph when the topic or speaker changes. "
    "Write [unclear] where you cannot make out the words."
)


def get_recording():
    """Let the user upload a file or record one. Returns it, or None."""
    source = st.radio(t("audio_source"), ["Upload a file", "Record now"], format_func=t,
                      horizontal=True, key="audio_source")
    if source == "Upload a file":
        return st.file_uploader(t("upload_recording"), type=TYPES, key="audio_file")

    recording = st.audio_input(t("record_prompt"), key="microphone")
    if recording:
        st.download_button(t("save_recording"), recording.getvalue(),
                           file_name="my_recording.wav", mime="audio/wav", key="save_recording")
    return recording


def ask(api_key, model, instruction, uploaded):
    """Send the recording and an instruction to Gemini and return the answer."""
    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=600_000))
    suffix = Path(uploaded.name).suffix.lower()

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"recording{suffix}"
        path.write_bytes(uploaded.getvalue())
        audio = client.files.upload(file=str(path), config={"mime_type": MIME_TYPES[suffix]})

    try:
        # Wait until Google finishes preparing the file (about 5 minutes at most)
        for _ in range(150):
            if audio.state.name != "PROCESSING":
                break
            time.sleep(2)
            audio = client.files.get(name=audio.name)
        if audio.state.name != "ACTIVE":
            raise RuntimeError("Google could not prepare this audio file.")

        response = client.models.generate_content(
            model=model,
            contents=[instruction, audio],
            config=types.GenerateContentConfig(
                thinking_config=types.ThinkingConfig(thinking_level="low")
            ),
        )
        if not response.text:
            raise RuntimeError("Gemini returned an empty answer. Please try again.")
        if response.candidates[0].finish_reason.name == "MAX_TOKENS":
            return response.text + "\n\n**[Cut off: try a shorter recording.]**"
        return response.text
    finally:
        client.files.delete(name=audio.name)   # remove the recording from Google
