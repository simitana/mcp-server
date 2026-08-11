from .config import SUPPORTED_VERSIONS
from .errors import McpError
from .headers import derive_principal, validate_transport_headers
from .meta import extract_meta, require_capability, require_supported_version, server_meta
from .state import StateError, sign_state, verify_state
from .tools import TOOL_DEFINITIONS, TOOLS


def jsonrpc_success(request_id, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def jsonrpc_error(request_id, code: int, message: str, data=None) -> dict:
    error = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return {"jsonrpc": "2.0", "id": request_id, "error": error}


def build_discover_result() -> dict:
    return {
        "resultType": "complete",
        "supportedVersions": SUPPORTED_VERSIONS,
        "capabilities": {"tools": {}},
        "instructions": "Demonstrates the Multi Round-Trip Requests pattern with elicitation and sampling backed tools.",
        "_meta": server_meta(),
    }


def build_tools_list_result() -> dict:
    return {"resultType": "complete", "tools": TOOL_DEFINITIONS, "_meta": server_meta()}


def handle_tools_call(params: dict, client_capabilities: dict, principal: str) -> dict:
    name = params.get("name")
    handler = TOOLS.get(name)
    if handler is None:
        raise McpError(-32602, f"Unknown tool: {name}")

    arguments = params.get("arguments") or {}
    input_responses = params.get("inputResponses")
    request_state = params.get("requestState")

    if request_state is not None:
        try:
            verify_state(request_state, tool=name, arguments=arguments, principal=principal)
        except StateError as exc:
            raise McpError(-32602, str(exc)) from exc

    outcome = handler(arguments, input_responses)

    if outcome.kind == "input_required":
        require_capability(client_capabilities, outcome.required_capability)
        token = sign_state(tool=name, arguments=arguments, principal=principal)
        return {
            "resultType": "input_required",
            "inputRequests": outcome.input_requests,
            "requestState": token,
            "_meta": server_meta(),
        }

    return {**outcome.result, "resultType": "complete", "_meta": server_meta()}


def dispatch(body: dict, headers) -> tuple[int, dict]:
    request_id = body.get("id")
    method = body.get("method")
    params = body.get("params") or {}

    try:
        if body.get("jsonrpc") != "2.0" or not method:
            raise McpError(-32600, "Invalid Request")

        protocol_version, client_capabilities, _client_info = extract_meta(params)
        require_supported_version(protocol_version)

        mcp_name = params.get("name") if method == "tools/call" else None
        validate_transport_headers(headers, protocol_version, method, mcp_name)

        principal = derive_principal(headers)

        if method == "server/discover":
            result = build_discover_result()
        elif method == "tools/list":
            result = build_tools_list_result()
        elif method == "tools/call":
            result = handle_tools_call(params, client_capabilities, principal)
        else:
            raise McpError(-32601, f"Method not found: {method}", http_status=404)

        return 200, jsonrpc_success(request_id, result)
    except McpError as exc:
        return exc.http_status, jsonrpc_error(request_id, exc.code, exc.message, exc.data)
