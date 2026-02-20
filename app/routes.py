from __future__ import annotations

import json
from typing import Any

import orjson
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sse_starlette.sse import EventSourceResponse

from .db import create_inbox, delete_inbox, get_request, inbox_exists, insert_request, list_requests
from .events import bus
from .utils import make_replay_curl, pick_content_type, pretty_json
from .views import templates

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request=request, name="home.html", context={"request": request})


@router.post("/i/{inbox_id}/delete")
async def delete_inbox_route(inbox_id: str) -> RedirectResponse:
    if not await inbox_exists(inbox_id):
        raise HTTPException(status_code=404, detail="Inbox not found")
    await delete_inbox(inbox_id)
    return RedirectResponse(url="/", status_code=303)


@router.get("/i/{inbox_id}/_table", response_class=HTMLResponse)
async def inbox_table_partial(inbox_id: str, request: Request):
    if not await inbox_exists(inbox_id):
        raise HTTPException(status_code=404, detail="Inbox not found")

    requests = await list_requests(inbox_id)
    return templates.TemplateResponse(
        request=request,
        name="_requests_table.html",
        context={"request": request, "inbox_id": inbox_id, "requests": requests},
    )


@router.get("/i/{inbox_id}/events")
async def inbox_events(inbox_id: str):
    if not await inbox_exists(inbox_id):
        raise HTTPException(status_code=404, detail="Inbox not found")

    q = bus.subscribe(inbox_id)

    async def gen():
        try:
            # initial hello
            yield {"event": "hello", "data": inbox_id}
            while True:
                req_id = await q.get()
                yield {"event": "request", "data": req_id}
        finally:
            bus.unsubscribe(inbox_id, q)

    return EventSourceResponse(gen())


@router.post("/inboxes")
async def create_inbox_route() -> RedirectResponse:
    inbox = await create_inbox()
    return RedirectResponse(url=f"/i/{inbox.id}", status_code=303)


@router.api_route("/i/{inbox_id}", methods=["GET"], response_class=HTMLResponse)
async def inbox_page(inbox_id: str, request: Request):
    if not await inbox_exists(inbox_id):
        raise HTTPException(status_code=404, detail="Inbox not found")

    base_url = str(request.base_url).rstrip("/")
    inbox_url = f"{base_url}/hook/{inbox_id}"

    requests = await list_requests(inbox_id)

    return templates.TemplateResponse(
        request=request,
        name="inbox.html",
        context={
            "request": request,
            "inbox_id": inbox_id,
            "inbox_url": inbox_url,
            "requests": requests,
            "events_url": f"{base_url}/i/{inbox_id}/events",
        },
    )


@router.api_route("/hook/{inbox_id}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
@router.api_route("/hook/{inbox_id}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
async def capture_any(inbox_id: str, request: Request, path: str = "") -> dict[str, Any]:
    if not await inbox_exists(inbox_id):
        raise HTTPException(status_code=404, detail="Inbox not found")

    body = await request.body()

    # Best-effort body text decoding for display.
    body_text: str | None = None
    if body:
        try:
            body_text = body.decode("utf-8")
        except UnicodeDecodeError:
            body_text = None

    headers_dict = {k: v for k, v in request.headers.items()}
    headers_json = orjson.dumps(headers_dict).decode("utf-8")

    req_id = await insert_request(
        inbox_id=inbox_id,
        method=request.method,
        path=f"/{path}" if path else "/",
        query=str(request.url.query or ""),
        headers_json=headers_json,
        body=body if body else None,
        body_text=body_text,
    )

    await bus.publish(inbox_id, req_id)

    return {"ok": True, "id": req_id, "inbox": inbox_id}


@router.get("/i/{inbox_id}/r/{req_id}", response_class=HTMLResponse)
async def request_page(inbox_id: str, req_id: str, request: Request):
    if not await inbox_exists(inbox_id):
        raise HTTPException(status_code=404, detail="Inbox not found")

    req = await get_request(inbox_id, req_id)
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")

    headers = json.loads(req.headers_json)
    headers_pretty = json.dumps(headers, indent=2, sort_keys=True)

    base_url = str(request.base_url).rstrip("/")
    hook_url = f"{base_url}/hook/{inbox_id}{req.path}"
    content_type = pick_content_type(headers)
    replay_curl = make_replay_curl(url=hook_url, method=req.method, content_type=content_type, body_text=req.body_text)

    # Pretty-print JSON bodies when possible (without altering stored data).
    body_text = req.body_text
    if body_text and (content_type or "").lower().startswith("application/json"):
        body_text = pretty_json(body_text)
        req = type(req)(**{**req.__dict__, "body_text": body_text})  # dataclass copy

    return templates.TemplateResponse(
        request=request,
        name="request.html",
        context={
            "request": request,
            "inbox_id": inbox_id,
            "req": req,
            "headers_pretty": headers_pretty,
            "replay_curl": replay_curl,
        },
    )
