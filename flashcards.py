"""Flashcards made from a quiz."""
import json

import streamlit as st
from google import genai
from google.genai import types
from pydantic import BaseModel

from texts import t

PROMPT = (
    "Turn the quiz below into study flashcards, one card per question. "
    "'question' is the question; for multiple choice, include the options as a Markdown list. "
    "'answer' is the correct answer, kept short. 'explanation' is a brief reason in one or two "
    "sentences, or an empty string. Use only what is in the quiz, and keep the quiz's language."
)


class Card(BaseModel):
    question: str
    answer: str
    explanation: str


def make(api_key, model, quiz_text):
    """Ask Gemini for flashcards. Returns them as JSON text."""
    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=120_000))
    response = client.models.generate_content(
        model=model,
        contents=f"{PROMPT}\n\n--- QUIZ ---\n{quiz_text}",
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=list[Card],
            thinking_config=types.ThinkingConfig(thinking_level="low"),
        ),
    )
    cards = parse(response.text)
    if not cards:
        raise RuntimeError("Gemini returned no flashcards. Please try again.")
    return json.dumps(cards, ensure_ascii=False)


def parse(json_text):
    """JSON text to a list of cards. Returns [] if it isn't usable."""
    try:
        data = json.loads(json_text)
    except (TypeError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    return [
        {"question": str(c["question"]), "answer": str(c["answer"]),
         "explanation": str(c.get("explanation", ""))}
        for c in data
        if isinstance(c, dict) and c.get("question") and c.get("answer")
    ]


def to_markdown(json_text):
    """Flashcards as Markdown text, for downloads and PDF."""
    parts = []
    for number, card in enumerate(parse(json_text), 1):
        part = f"### {number}.\n\n{card['question']}\n\n**{t('answer_label')}:** {card['answer']}"
        if card["explanation"]:
            part += f"\n\n{card['explanation']}"
        parts.append(part)
    return "\n\n---\n\n".join(parts)


def _step(pos_key, flip_key, step, total):
    st.session_state[pos_key] = (st.session_state.get(pos_key, 0) + step) % total
    st.session_state[flip_key] = False


def _flip(flip_key):
    st.session_state[flip_key] = not st.session_state.get(flip_key, False)


def show(json_text, key):
    """Show one card at a time, with Previous / Show answer / Next buttons."""
    cards = parse(json_text)
    if not cards:
        st.info(t("no_cards"))
        return
    pos_key, flip_key = f"pos_{key}", f"flip_{key}"
    position = min(st.session_state.get(pos_key, 0), len(cards) - 1)
    flipped = st.session_state.get(flip_key, False)
    card = cards[position]

    with st.container(border=True):
        st.caption(t("card_of", number=position + 1, total=len(cards)))
        if flipped:
            st.markdown(f"**{t('answer_label')}:** {card['answer']}")
            if card["explanation"]:
                st.caption(card["explanation"])
        else:
            st.markdown(card["question"])

    left, middle, right = st.columns(3)
    left.button(t("prev"), key=f"prev_{key}", width="stretch",
                on_click=_step, args=(pos_key, flip_key, -1, len(cards)))
    middle.button(t("show_question") if flipped else t("show_answer"), key=f"flip_btn_{key}",
                  type="primary", width="stretch", on_click=_flip, args=(flip_key,))
    right.button(t("next"), key=f"next_{key}", width="stretch",
                 on_click=_step, args=(pos_key, flip_key, 1, len(cards)))
