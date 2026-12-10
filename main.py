import json

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

import db
from state import manager
from validator import validate_event

app = FastAPI(title="Night Watch API", version="1.0.0")


@app.on_event("startup")
async def startup():
    try:
        await db.init_db()
        await manager.load_from_db()
    except Exception:
        pass


@app.on_event("shutdown")
async def shutdown():
    await db.close_db()


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/decide", openapi_extra={"requestBody": {"content": {"application/json": {"schema": {"type": "object"}, "example": {"session_id": "S-014", "seq": 1, "type": "SESSION_START", "ts": "2026-12-10T22:30:00+06:00", "received_at": "2026-12-10T22:30:00+06:00", "config": {}}}}, "required": True}})
async def decide(request: Request):
    try:
        raw = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"error": "MALFORMED_JSON"})
    if not isinstance(raw, dict):
        return JSONResponse(status_code=400, content={"error": "MALFORMED_JSON"})

    session_id = raw.get("session_id")
    etype = raw.get("type")
    if etype == "SESSION_START":
        session_state = None
    else:
        session_state = manager.get(session_id) if isinstance(session_id, str) else None

    err = validate_event(raw, session_state)
    if err is not None:
        if err in ("PAYLOAD_MISMATCH", "STALE_SEQ"):
            status = 409
        elif err == "COMPILATION_FAILED":
            status = 422
        else:
            status = 400
        return JSONResponse(status_code=status, content={"error": err})

    status, body = await manager.handle_decide(raw)
    return JSONResponse(status_code=status, content=body)
