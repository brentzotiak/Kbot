"""Optional short replies. The API can never introduce unapproved copy."""

import http.client
import json
import os
import sqlite3
from contextlib import closing

from . import storage


def monthly_limit():
    if not os.environ.get("KBOT_PHRASE_API_KEY"):
        return 0
    try:
        cents = int(os.environ.get("KBOT_PHRASE_MONTHLY_CENTS", "0"))
    except ValueError:
        return 0
    return cents if 1 <= cents <= 100 else 0


def _generate(body):
    # No redirects, retries, visitor input, contact data or configurable host.
    with closing(http.client.HTTPSConnection("api.anthropic.com", timeout=3)) as client:
        client.request("POST", "/v1/messages", body, headers={
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01",
            "x-api-key": os.environ["KBOT_PHRASE_API_KEY"],
        })
        response = client.getresponse()
        if response.status != 200:
            return None
        result = json.loads(response.read(8192))
        return result["content"][0]["text"].strip()


def answer(passage):
    original, short = passage["answer"], passage["short"]
    limit = monthly_limit()
    if not limit or not short:
        return original

    # Only reviewed, public passages with a second approved wording are eligible.
    prompt = (
        "Return only the short wording verbatim if supported by the source. "
        "Otherwise return KEEP.\n"
        f"Source: {passage['excerpt']}\nFull answer: {original}\nShort wording: {short}"
    )
    body = json.dumps({
        "model": "claude-haiku-5-5", "max_tokens": 96,
        "messages": [{"role": "user", "content": prompt}],
    }).encode("utf-8")
    # One cent reserved per attempt, well above the fixed model's cost for
    # this bounded input and output. Never hold a database lock during a call.
    try:
        if len(body) <= 2048 and storage.reserve_phrase_call(limit) and _generate(body) == short:
            return short
    except (sqlite3.Error, OSError, http.client.HTTPException, ValueError, KeyError,
            IndexError, TypeError, AttributeError):
        pass
    return original
