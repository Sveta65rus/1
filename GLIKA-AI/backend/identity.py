"""GLIKA AI identity prompt loader and chat-message integration.

This module is intentionally isolated from the existing Unity game and from
the live gateway. Import apply_glika_identity() from the FastAPI gateway when
integrating the identity into /v1/chat/completions.
"""
from pathlib import Path
from typing import Any

PROMPT_PATH = (
    Path(__file__).resolve().parents[1]
    / "prompts"
    / "system-prompt-ru.md"
)


def load_identity_prompt() -> str:
    """Load the canonical Russian GLIKA AI identity prompt."""
    return PROMPT_PATH.read_text(encoding="utf-8").strip()


def apply_glika_identity(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return chat messages with the GLIKA identity as the first system prompt.

    Existing system messages are preserved after the identity instructions.
    The input list and its dictionaries are not mutated.
    """
    result = [dict(message) for message in messages]
    identity = load_identity_prompt()

    for index, message in enumerate(result):
        if message.get("role") == "system":
            current = message.get("content", "")
            if not isinstance(current, str):
                current = str(current)
            if identity not in current:
                message["content"] = f"{identity}\n\n{current}".strip()
            return result

    result.insert(0, {"role": "system", "content": identity})
    return result
