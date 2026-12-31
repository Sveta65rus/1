# Backend integration

## Identity prompt

`identity.py` loads the canonical prompt from
`../prompts/system-prompt-ru.md` and adds it to OpenAI-compatible chat
messages without mutating the caller's input.

In the existing FastAPI `/v1/chat/completions` handler, after parsing the
request JSON and before forwarding it to llama-server, integrate:

```python
from backend.identity import apply_glika_identity

payload["messages"] = apply_glika_identity(payload.get("messages", []))
```

If the gateway runs with `/opt/glika-ai` as its application root and this
repository layout is copied there, make sure that root is on Python's import
path. Alternatively import the module using the package layout chosen by the
deployment.

Do not change llama.cpp's model chat template merely to set assistant identity.
The gateway should send the system message; llama.cpp's model-provided chat
template formats that message for the model. Inspect the active model metadata
and a real request before considering any template override.

## Verification

Run from the GLIKA-AI directory:

```bash
python -m unittest discover -s tests -v
```

The live server has not been changed by this repository commit. Integrate and
test in a staging copy before restarting the production service.
