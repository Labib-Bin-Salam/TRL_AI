"""Streamlit app for an internal AI assistant MVP."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx

from utils.ai import get_ai_response, load_company_documents

LOG_FILE = Path("project/chat_logs.jsonl")
ALLOWED_DOMAIN = "@trl.com"


def init_state() -> None:
    st.session_state.setdefault("logged_in", False)
    st.session_state.setdefault("user_email", "")
    st.session_state.setdefault("messages", [])


def valid_company_email(email: str) -> bool:
    return email.strip().lower().endswith(ALLOWED_DOMAIN)


def log_interaction(email: str, question: str, response: str) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "user_email": email,
        "question": question,
        "response": response,
    }
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def render_login() -> None:
    st.title("Internal AI Assistant")
    st.subheader("Company Login")

    email = st.text_input("Enter your company email", placeholder="name@trl.com")

    if st.button("Log in", type="primary"):
        if valid_company_email(email):
            st.session_state.logged_in = True
            st.session_state.user_email = email.strip().lower()
            st.success("Logged in successfully.")
            st.rerun()
        else:
            st.error("Access denied. Only @trl.com emails are allowed.")


def render_chat() -> None:
    st.title("Internal AI Assistant")
    st.caption(f"Logged in as: {st.session_state.user_email}")

    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("Clear chat"):
            st.session_state.messages = []
            st.rerun()
    with col2:
        if st.button("Log out"):
            st.session_state.logged_in = False
            st.session_state.user_email = ""
            st.session_state.messages = []
            st.rerun()

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    prompt = st.chat_input("Ask a question about company policies or anything else")
    if not prompt:
        return

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    docs_context = load_company_documents("project/data")

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            answer = get_ai_response(user_question=prompt, document_context=docs_context)
        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
    log_interaction(st.session_state.user_email, prompt, answer)


def main() -> None:
    if get_script_run_ctx() is None:
        print("This app must be run with: streamlit run project/app.py")
        return

    st.set_page_config(page_title="Internal AI Assistant", page_icon="🧠", layout="centered")
    init_state()
    if st.session_state.logged_in:
        render_chat()
    else:
        render_login()


if __name__ == "__main__":
    main()
