from .config import SUPPORTED_VERSIONS
from .errors import McpError

PROTOCOL_VERSION_KEY = "io.modelcontextprotocol/protocolVersion"
CLIENT_INFO_KEY = "io.modelcontextprotocol/clientInfo"
CLIENT_CAPABILITIES_KEY = "io.modelcontextprotocol/clientCapabilities"
SERVER_INFO_KEY = "io.modelcontextprotocol/serverInfo"


def extract_meta(params):
    meta = params.get("_meta")
    if not isinstance(meta, dict):
        raise McpError(-32602, "params._meta is required")

    protocol_version = meta.get(PROTOCOL_VERSION_KEY)
    if not protocol_version:
        raise McpError(-32602, f"_meta.{PROTOCOL_VERSION_KEY} is required")

    client_capabilities = meta.get(CLIENT_CAPABILITIES_KEY)
    if client_capabilities is None:
        raise McpError(-32602, f"_meta.{CLIENT_CAPABILITIES_KEY} is required")

    client_info = meta.get(CLIENT_INFO_KEY)
    return protocol_version, client_capabilities, client_info


def require_supported_version(protocol_version):
    if protocol_version not in SUPPORTED_VERSIONS:
        raise McpError(
            -32022,
            f"Unsupported protocol version: {protocol_version}",
            data={"supported": SUPPORTED_VERSIONS},
        )


def require_capability(client_capabilities, capability):
    if capability not in client_capabilities:
        raise McpError(
            -32021,
            f"Missing required client capability: {capability}",
            data={"requiredCapabilities": [capability]},
        )


def server_meta():
    from .config import SERVER_NAME, SERVER_VERSION

    return {SERVER_INFO_KEY: {"name": SERVER_NAME, "version": SERVER_VERSION}}
