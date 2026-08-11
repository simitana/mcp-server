import os

PROTOCOL_VERSION = "2026-07-28"
SUPPORTED_VERSIONS = [PROTOCOL_VERSION]

STATE_SECRET = os.environ["MCP_STATE_SECRET"]
STATE_TTL_SECONDS = int(os.environ.get("MCP_STATE_TTL_SECONDS", "300"))
ALLOWED_ORIGINS = set(filter(None, os.environ.get("MCP_ALLOWED_ORIGINS", "").split(",")))

SERVER_NAME = "mcp-mrtr-demo"
SERVER_VERSION = "1.0.0"
