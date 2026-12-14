import json
from functools import lru_cache

from google import genai
from google.genai import types

from app import config as c

from .prompt_templates import CHECK, SYSTEM


def error(exc):
    code = getattr(exc, "code", None)
    if code == 429:
        return c.Failure(
            "Gemini rate limit reached. Retry later or check free quota.", 429
        )
    if code in (400, 401, 403, 404):
        return c.Failure(
            "Verify Gemini key, regional access and GEMINI_MODEL in .env.", 502
        )
    return c.Failure(
        "Gemini request failed. Check connectivity, model access and timeout.", 502
    )


@lru_cache(maxsize=1)
def client(model):
    if not c.key():
        raise c.Failure("Set GEMINI_API_KEY in .env and restart the API.")
    if "flash" not in model.lower():
        raise c.Failure("Choose an available free-tier Gemini Flash model.")
    try:
        api = genai.Client(
            api_key=c.key(),
            vertexai=False,
            http_options=types.HttpOptions(
                timeout=c.TIMEOUT, retry_options=types.HttpRetryOptions(attempts=1)
            ),
        )
        info = api.models.get(model=model)
        if info.supported_actions and "generateContent" not in info.supported_actions:
            raise c.Failure("Configured model does not support generateContent.")
        return api
    except c.Failure:
        raise
    except Exception as exc:  # noqa: BLE001 - redact upstream details
        raise error(exc) from None


def call(prompt, question, rows, candidate=None):
    api = client(c.MODEL)
    payload = {r["chunk_id"]: r["text"] for r in rows}
    data = (
        "<context>\n"
        + json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
        + "\n</context>\n"
    )
    data += json.dumps(
        {"question": question, "candidate": candidate}, ensure_ascii=False
    )
    try:
        result = api.models.generate_content(
            model=c.MODEL,
            contents=data,
            config=types.GenerateContentConfig(
                system_instruction=prompt,
                temperature=0,
                response_mime_type="application/json"
                if candidate is not None
                else "text/plain",
            ),
        )
        return (result.text or "").strip()
    except Exception as exc:  # noqa: BLE001 - redact upstream details
        raise error(exc) from None


def generate(question, rows):
    return call(SYSTEM, question, rows)


def verify(question, rows, candidate):
    try:
        return json.loads(call(CHECK, question, rows, candidate))
    except ValueError:
        return {}
