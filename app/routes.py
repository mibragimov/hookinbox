from __future__ import annotations

import json
from typing import Any

import orjson
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .db import create_inbox, inbox_exists, insert_request
from .main import templates

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request=request, name="home.html", context={"request": request})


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

    return templates.TemplateResponse(
        request=request,
        name="inbox.html",
        context={"request": request, "inbox_id": inbox_id, "inbox_url": inbox_url},
    )


@router.api_route("/hook/{inbox_id}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
async def capture_any(inbox_id: str, path: str, request: Request) -> dict[str, Any]:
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
        path=f"/{path}",
        query=str(request.url.query or ""),
        headers_json=headers_json,
        body=body if body else None,
        body_text=body_text,
    )

    return {"ok": True, "id": req_id}
