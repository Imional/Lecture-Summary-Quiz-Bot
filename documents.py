"""Everything about PDF and Markdown files."""
import pymupdf
from google import genai
from google.genai import types

TYPES = ["pdf", "md"]
MAX_CHARS = 100_000   # longer files are cut here to save time

SUMMARY_PROMPT = (
    "Summarize the key concepts of the lecture material below for a university "
    "student majoring in the subject. Use clear Markdown headings and bullet points."
)
QUIZ_PROMPT = (
    "Based on the lecture material below, write 5 likely exam questions "
    "(3 multiple choice, 2 short answer). Put all answers and explanations at the bottom."
)


def read_file(uploaded):
    """Turn an uploaded PDF or Markdown file into plain text."""
    data = uploaded.getvalue()
    if uploaded.name.lower().endswith(".md"):
        return data.decode("utf-8-sig", errors="replace")
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        return "\n".join(page.get_text() for page in doc)


def ask(api_key, model, instruction, material):
    """Send the text to Gemini and give back the answer piece by piece."""
    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=120_000))
    stream = client.models.generate_content_stream(
        model=model,
        contents=f"{instruction}\n\n--- MATERIAL ---\n{material}",
        config=types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(thinking_level="low")
        ),
    )
    for chunk in stream:
        if chunk.text:
            yield chunk.text
