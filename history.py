"""Saving, listing, renaming and deleting each person's past work (logged-in users only)."""
import hashlib
import json
import re
import shutil
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).with_name("history_data")   # one sub-folder per person
MAX_ORIGINAL_BYTES = 25_000_000   # bigger uploads are not kept, only the results
MAX_ITEMS_SHOWN = 30


# ----- Files on disk -----
def _person_folder(user):
    return ROOT / hashlib.sha256(user.encode()).hexdigest()[:16]


def _item_folder(user, item_id):
    if not re.fullmatch(r"[0-9a-z-]+", item_id):
        raise ValueError("Bad item id")
    return _person_folder(user) / item_id


def _write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def load(user, item_id):
    path = _item_folder(user, item_id) / "item.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def list_items(user):
    """All saved items of this person, newest first."""
    items = []
    for path in _person_folder(user).glob("*/item.json"):
        try:
            items.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return sorted(items, key=lambda item: item["created"], reverse=True)


def save_result(user, item_id, kind, uploaded, name, result):
    """Save one result. Creates the item the first time. Returns the item's id."""
    item = load(user, item_id) if item_id else None
    if item is None:
        now = datetime.now()
        item_id = now.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
        folder = _item_folder(user, item_id)
        folder.mkdir(parents=True)
        data = uploaded.getvalue()
        original = ""
        if len(data) <= MAX_ORIGINAL_BYTES:
            suffix = re.sub(r"[^.a-z0-9]", "", Path(uploaded.name).suffix.lower())[:10]
            original = f"original{suffix}"
            (folder / original).write_bytes(data)
        stem = Path(uploaded.name).stem.strip()
        if not stem or stem.lower() in ("audio", "recording"):
            stem = f"Recording {now:%Y-%m-%d %H:%M}"
        item = {"id": item_id, "title": stem[:80], "kind": kind, "filename": uploaded.name,
                "original": original, "created": now.isoformat(timespec="seconds"), "results": {}}
    item["results"][name] = result
    _write_json(_item_folder(user, item_id) / "item.json", item)
    return item_id


def rename(user, item_id, title):
    item = load(user, item_id)
    title = title.strip()[:80]
    if item and title:
        item["title"] = title
        _write_json(_item_folder(user, item_id) / "item.json", item)


def delete(user, item_id):
    shutil.rmtree(_item_folder(user, item_id), ignore_errors=True)


# ----- What the person sees -----
def open_item(item_id):
    st.session_state.view_id = item_id


def close_item():
    st.session_state.view_id = None


def show_sidebar(user):
    """The history list in the sidebar. user is None for guests."""
    st.sidebar.header("History")
    if user is None:
        st.sidebar.info("Guest mode: nothing is saved. Log in to keep a history of your "
                        "uploads and results.")
        st.sidebar.button("Sign up / Log in with Google", type="primary", on_click=st.login)
        return
    st.sidebar.button("➕ New upload", on_click=close_item, width="stretch")
    items = list_items(user)
    if not items:
        st.sidebar.caption("Nothing saved yet.")
    for item in items[:MAX_ITEMS_SHOWN]:
        selected = item["id"] == st.session_state.get("view_id")
        st.sidebar.button(item["title"][:32], key=f"open_{item['id']}", on_click=open_item,
                          args=(item["id"],), type="primary" if selected else "secondary",
                          width="stretch")
    if len(items) > MAX_ITEMS_SHOWN:
        st.sidebar.caption(f"Showing the newest {MAX_ITEMS_SHOWN} of {len(items)}.")


def show_item(user):
    """Show the opened history item. Returns True if one was shown."""
    item_id = st.session_state.get("view_id")
    if not item_id:
        return False
    item = load(user, item_id)
    if item is None:
        st.session_state.view_id = None
        return False

    st.button("← Back to new upload", on_click=close_item)
    title = st.text_input("Title", value=item["title"], key=f"title_{item_id}")
    if st.button("Save title") and title.strip():
        rename(user, item_id, title)
        st.rerun()
    st.caption(f"{item['kind']} · {item['filename']} · {item['created'].replace('T', ' ')}")

    original = _item_folder(user, item_id) / item["original"] if item["original"] else None
    if original and original.exists():
        st.download_button("Download the original file", original.read_bytes(),
                           file_name=item["filename"], key=f"original_{item_id}")
    else:
        st.caption("The original file was too large to keep.")

    for name, result in item["results"].items():
        with st.container(border=True):
            st.subheader(name)
            st.markdown(result)
            st.download_button(f"Download {name.lower()}", result,
                               file_name=f"{name.lower()}.md", key=f"download_{item_id}_{name}")

    with st.expander("Delete this item"):
        sure = st.checkbox("I'm sure. This cannot be undone.", key=f"sure_{item_id}")
        if st.button("Delete", disabled=not sure):
            delete(user, item_id)
            st.session_state.view_id = None
            st.rerun()
    return True
