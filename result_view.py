"""Shows one result (summary, quiz, transcript or flashcards) with its download buttons."""
import streamlit as st

import flashcards
import pdf_export
from texts import t


def show_result(name, result, title, key):
    with st.container(border=True):
        st.subheader(t(name))
        if name == "Flashcards":
            flashcards.show(result, key)
            result = flashcards.to_markdown(result)
        else:
            st.markdown(result)
        pdf_export.download_buttons(name, result, title, key=key)
