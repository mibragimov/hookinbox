# HookInbox

A tiny, self-hosted **webhook inbox** (like webhook.site) for capturing and inspecting HTTP requests.

- Create an inbox
- Send any HTTP method to it
- See headers/body/query params
- Live updates via Server-Sent Events (SSE)

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

uvicorn app.main:app --reload
```

Open: http://localhost:8000

## Deploy (Render)

This repo includes a `render.yaml` blueprint.

1. Create a new Render Blueprint from this repo
2. Set `PYTHON_VERSION` if needed (Render defaults are usually fine)
3. Deploy

The service will be available at the Render URL.
