from .errors import McpError

SENTINEL_PREFIX = "=?base64?"
SENTINEL_SUFFIX = "?="


def decode_header_value(value: str) -> str:
    if value.startswith(SENTINEL_PREFIX) and value.endswith(SENTINEL_SUFFIX):
        import base64

        encoded = value[len(SENTINEL_PREFIX) : -len(SENTINEL_SUFFIX)]
        return base64.b64decode(encoded).decode("utf-8")
    return value


def validate_transport_headers(headers, protocol_version: str, method: str, name: str | None):
    header_protocol_version = headers.get("mcp-protocol-version")
    if header_protocol_version != protocol_version:
        raise McpError(-32020, "Header mismatch: MCP-Protocol-Version does not match body _meta")

    header_method = headers.get("mcp-method")
    if header_method != method:
        raise McpError(-32020, "Header mismatch: Mcp-Method does not match body method")

    if name is not None:
        header_name = headers.get("mcp-name")
        if header_name is None:
            raise McpError(-32020, "Header mismatch: Mcp-Name is required for this method")
        if decode_header_value(header_name) != name:
            raise McpError(-32020, "Header mismatch: Mcp-Name does not match body params.name")


def derive_principal(headers) -> str:
    return headers.get("x-client-id", "anonymous")
