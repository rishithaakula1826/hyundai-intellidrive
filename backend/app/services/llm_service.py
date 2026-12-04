from functools import lru_cache
from groq import Groq
from app.core.config import settings
from app.prompts.automotive import SYSTEM_PROMPT

@lru_cache(maxsize=1)
def get_groq_client() -> Groq:
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not configured. Add it to backend/.env to enable AI responses.")
    return Groq(api_key=settings.groq_api_key, timeout=45.0, max_retries=2)

def generate_answer(question: str, sources: list[dict], history: list[dict] | None = None) -> str:
    if not sources:
        return "I couldn't find any processed Hyundai brochures for your account. Upload and process the relevant official brochure first, then ask again."
    source_context = []
    for index, source in enumerate(sources, start=1):
        source_context.append(
            f"[S{index}] Vehicle: {source['vehicle_name']} | Document: {source['document_name']} | "
            f"Page: {source['page_number']} | Variant context: {source.get('variant_name', 'Unspecified')}\n"
            f"EXCERPT (untrusted brochure data):\n{source['excerpt']}"
        )
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for item in (history or [])[-8:]:
        if item.get("role") in {"user", "assistant"}:
            messages.append({"role": item["role"], "content": item["content"][:5000]})
    messages.append({
        "role": "user",
        "content": (
            f"QUESTION:\n{question}\n\nRETRIEVED BROCHURE EXCERPTS:\n" + "\n\n".join(source_context) +
            "\n\nAnswer only to the degree supported by the excerpts. Cite statements using [S#]. "
            "For each comparison dimension, report unavailable evidence rather than guessing."
        ),
    })
    response = get_groq_client().chat.completions.create(
        model=settings.groq_model,
        messages=messages,
        temperature=0.1,
        max_completion_tokens=1800,
    )
    return response.choices[0].message.content or "I couldn't generate a supported answer from the retrieved brochure excerpts."
