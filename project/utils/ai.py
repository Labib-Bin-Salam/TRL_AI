"""AI utilities for the internal assistant."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from openai import OpenAI


def load_company_documents(data_dir: str | Path = "project/data") -> str:
    """Load all .txt files from the data directory into one context string."""
    path = Path(data_dir)
    if not path.exists():
        return "No company documents found."

    sections: list[str] = []
    for file_path in sorted(path.glob("*.txt")):
        try:
            content = file_path.read_text(encoding="utf-8").strip()
            sections.append(f"# {file_path.name}\n{content}")
        except OSError:
            sections.append(f"# {file_path.name}\n[Unreadable file]")

    return "\n\n".join(sections) if sections else "No company documents found."


def _build_messages(user_question: str, document_context: str) -> list[dict[str, str]]:
    system_prompt = (
        "You are an internal company AI assistant for TRL. "
        "Answer clearly and concisely. Use the provided company documents when relevant. "
        "If you are unsure or the answer is not in the documents/context, say you don't know. "
        "Do not fabricate policies, procedures, or facts. "
        "If a user asks for disallowed or unsafe actions, decline briefly."
    )

    return [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": (
                "Company document context:\n"
                f"{document_context}\n\n"
                f"User question:\n{user_question}"
            ),
        },
    ]


def get_ai_response(
    user_question: str,
    document_context: str,
    model: str = "gpt-4o-mini",
) -> str:
    """Send prompt to OpenAI and return the response text."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return "OpenAI API key not found. Please set OPENAI_API_KEY."

    try:
        client = OpenAI(api_key=api_key)
        response: Any = client.chat.completions.create(
            model=model,
            messages=_build_messages(user_question=user_question, document_context=document_context),
            temperature=0.2,
        )
        return response.choices[0].message.content or "I don't know."
    except Exception as exc:  # broad for robust UI feedback
        return f"AI request failed: {exc}"
