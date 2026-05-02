from openai import OpenAI
from pathlib import Path
import os

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def load_company_documents(folder: str) -> str:
    docs = []

    for file in Path(folder).glob("*.txt"):
        try:
            docs.append(file.read_text(encoding="utf-8"))
        except Exception:
            continue

    return "\n\n".join(docs)[:5000]


def get_ai_response(user_question: str, document_context: str) -> str:
    prompt = f"""
You are an internal company assistant.

- Most of the questions would be highway, road asset and safety related.
- If the question relates to company policies, use the context.
- If the context does not contain the answer, answer it with proper explanation.
- Always provide a helpful, clear response and make sure it's accurate.
- the questions can be anything reply with proper answer.

Context:
{document_context}

Question:
{user_question}
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a helpful internal assistant."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
    )

    return response.choices[0].message.content
