import streamlit as st

state = st.session_state


def t(ko, en):
    return ko if state.get("lang", "한국어") == "한국어" else en


def keep_lang():
    """Call before the language switch so the choice survives page changes."""
    if "lang" in state:
        state.lang = state.lang


def login_box():
    if "SUPABASE_URL" not in st.secrets:
        st.sidebar.info(t("게스트 모드: 저장되지 않아요.", "Guest mode: nothing is saved."))
        return
    if "user" in state:
        st.sidebar.success(state.user)
        if st.sidebar.button(t("로그아웃", "Log out")):
            state.db.auth.sign_out()
            del state["user"], state["db"]
            st.rerun()
        return
    with st.sidebar.form("login"):
        email = st.text_input(t("이메일", "Email"))
        password = st.text_input(t("비밀번호", "Password"), type="password")
        login = st.form_submit_button(t("로그인", "Log in"))
        signup = st.form_submit_button(t("회원가입", "Sign up"))
    st.sidebar.caption(t("로그인하지 않으면 저장되지 않아요.", "Without login, nothing is saved."))
    if not (login or signup):
        return
    try:
        from supabase import create_client
        # one client per visitor, so logins are never shared
        db = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
        creds = {"email": email, "password": password}
        if signup:
            db.auth.sign_up(creds)
            st.sidebar.info(t("확인 메일을 본 뒤 로그인하세요.", "Check your email, then log in."))
        else:
            db.auth.sign_in_with_password(creds)
            state.db, state.user = db, email
            st.rerun()
    except Exception as e:
        st.sidebar.error(str(e))
