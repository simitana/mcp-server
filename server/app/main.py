import socket

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .config import ALLOWED_ORIGINS
from .protocol import dispatch

app = FastAPI(title="mcp-mrtr-demo")
INSTANCE_ID = socket.gethostname()


@app.post("/mcp")
async def mcp_endpoint(request: Request):
    origin = request.headers.get("origin")
    if origin is not None and ALLOWED_ORIGINS and origin not in ALLOWED_ORIGINS:
        return JSONResponse(
            {"jsonrpc": "2.0", "error": {"code": -32600, "message": "Origin not allowed"}},
            status_code=403,
        )

    try:
        body = await request.json()
    except Exception:
        return JSONResponse(
            {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}},
            status_code=400,
        )

    if not isinstance(body, dict) or body.get("id") is None:
        return JSONResponse(
            {"jsonrpc": "2.0", "error": {"code": -32600, "message": "Notifications are not supported by this server"}},
            status_code=400,
        )

    status_code, response_body = dispatch(body, request.headers)
    return JSONResponse(response_body, status_code=status_code, headers={"X-Served-By": INSTANCE_ID})


@app.get("/healthz")
async def healthz():
    return {"status": "ok", "instance": INSTANCE_ID}
