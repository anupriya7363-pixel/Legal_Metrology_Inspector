import os

from google import genai

MODEL = "gemini-3.5-flash-lite"


def answer_from_rule(chunk: dict, question: str) -> str:
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    prompt = (
        "You answer questions about the Legal Metrology (Packaged Commodities) Rules, 2011. "
        "Use ONLY the rule text given below. If the text does not answer the question, say so. "
        "Do not add facts from outside the text.\n\n"
        f"Rule id: {chunk['id']}\n"
        f"Rule text:\n{chunk['text']}\n\n"
        f"Question: {question}"
    )
    resp = client.models.generate_content(model=MODEL, contents=prompt)
    return resp.text.strip()