#python -m streamlit run c:/Users/Labib/TRL_AI/project/app.py
"""Streamlit app for internal AI assistant with persistent login + per-user memory."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image

import streamlit as st

from utils.ai import get_ai_response, load_company_documents

st.set_page_config(page_title="Internal AI Assistant", page_icon="🧠")


# -----------------------------
# Logo
# -----------------------------
def show_logo():
    logo = Image.open("project/assets/logo.png")
    st.image(logo, width=190)


# -----------------------------
# Paths
# -----------------------------
CHAT_DIR = Path("project/chat_logs")
CHAT_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = Path("project/chat_logs.jsonl")
ALLOWED_DOMAIN = "@trl.co.uk"


# -----------------------------
# State
# -----------------------------
def init_state() -> None:
    st.session_state.setdefault("logged_in", False)
    st.session_state.setdefault("user_email", "")
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("docs_context", None)
    st.session_state.setdefault("show_upload", False)


# -----------------------------
# Persistence helpers
# -----------------------------
def persist_login(email: str):
    st.query_params["user"] = email


def get_persisted_login():
    return st.query_params.get("user", None)


# -----------------------------
# Auth
# -----------------------------
def valid_company_email(email: str) -> bool:
    return email.strip().lower().endswith(ALLOWED_DOMAIN)


# -----------------------------
# Chat storage per user
# -----------------------------
def get_user_chat_path(email: str) -> Path:
    safe_email = email.replace("@", "_at_").replace(".", "_")
    return CHAT_DIR / f"{safe_email}.json"


def load_user_messages(email: str):
    path = get_user_chat_path(email)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return []


def save_user_messages(email: str, messages):
    path = get_user_chat_path(email)
    path.write_text(json.dumps(messages, indent=2), encoding="utf-8")


# -----------------------------
# Logging
# -----------------------------
def log_interaction(email: str, question: str, response: str) -> None:
    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "user_email": email,
        "question": question,
        "response": response,
    }

    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


# -----------------------------
# LOGIN PAGE
# -----------------------------
def render_login() -> None:
    st.title("")
    show_logo()

    st.title("Internal AI Assistant")
    st.subheader("Company Login")

    email = st.text_input("Enter your company email", placeholder="name@trl.co.uk")

    if st.button("Log in", type="primary"):
        if valid_company_email(email):
            email = email.strip().lower()

            st.session_state.logged_in = True
            st.session_state.user_email = email
            st.session_state.messages = load_user_messages(email)

            persist_login(email)

            st.rerun()
        else:
            st.error("Only company emails allowed.")


# -----------------------------
# CHAT PAGE
# -----------------------------
def render_chat() -> None:
    show_logo()

    st.title("Internal AI Assistant")
    st.caption(f"Logged in as: {st.session_state.user_email}")

    # Load docs once
    if st.session_state.docs_context is None:
        with st.spinner("Loading company knowledge..."):
            st.session_state.docs_context = load_company_documents("project/data")

    docs_context = st.session_state.docs_context

    # -----------------------------
    # Logout
    # -----------------------------
    col1, col2 = st.columns(2)

    with col1:
        if st.button("Log out"):
            st.session_state.logged_in = False
            st.session_state.user_email = ""
            st.session_state.messages = []
            st.session_state.docs_context = None
            st.query_params.clear()
            st.rerun()

    # -----------------------------
    # Chat history
    # -----------------------------
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # -----------------------------
    # Upload toggle (+ button)
    # -----------------------------
    col_plus, col_input = st.columns([0.08, 0.92])

    with col_plus:
        if st.button("➕", key="upload_btn"):
            st.session_state.show_upload = not st.session_state.show_upload

    uploaded_context = ""

    if st.session_state.show_upload:
        uploaded_files = st.file_uploader(
            "Upload files",
            type=["txt", "pdf", "png", "jpg", "jpeg"],
            accept_multiple_files=True,
            label_visibility="collapsed"
        )

        if uploaded_files:
            for file in uploaded_files:
                if file.type == "text/plain":
                    uploaded_context += file.read().decode("utf-8") + "\n\n"

                elif "image" in file.type:
                    st.image(file, width=200)
                    uploaded_context += f"[Image: {file.name}]\n"

                elif file.name.endswith(".pdf"):
                    uploaded_context += f"[PDF: {file.name}]\n"

    # -----------------------------
    # Chat input
    # -----------------------------
    with col_input:
        prompt = st.chat_input("Message AI assistant...")

    if not prompt:
        return

    # -----------------------------
    # USER MESSAGE
    # -----------------------------
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    # -----------------------------
    # AI CONTEXT
    # -----------------------------
    combined_context = docs_context + "\n\n" + uploaded_context

    # -----------------------------
    # AI RESPONSE
    # -----------------------------
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            answer = get_ai_response(
                user_question=prompt,
                document_context=combined_context,
            )

        st.markdown(answer)

    # -----------------------------
    # SAVE
    # -----------------------------
    st.session_state.messages.append({"role": "assistant", "content": answer})

    save_user_messages(st.session_state.user_email, st.session_state.messages)

    log_interaction(st.session_state.user_email, prompt, answer)


# -----------------------------
# MAIN (WITH LOGIN PERSISTENCE)
# -----------------------------
def main() -> None:
    init_state()

    # 🔥 RESTORE LOGIN AFTER REFRESH
    saved_user = get_persisted_login()

    if saved_user and not st.session_state.logged_in:
        st.session_state.logged_in = True
        st.session_state.user_email = saved_user
        st.session_state.messages = load_user_messages(saved_user)

    if st.session_state.logged_in:
        render_chat()
    else:
        render_login()


if __name__ == "__main__":
    main()
