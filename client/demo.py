import uuid

import httpx

BASE_URL = "http://localhost:8080/mcp"
PROTOCOL_VERSION = "2026-07-28"


def base_meta():
    return {
        "io.modelcontextprotocol/protocolVersion": PROTOCOL_VERSION,
        "io.modelcontextprotocol/clientInfo": {"name": "mrtr-demo-client", "version": "1.0.0"},
        "io.modelcontextprotocol/clientCapabilities": {"elicitation": {}, "sampling": {}},
    }


def call(method: str, params: dict, name: str | None = None) -> dict:
    request_id = str(uuid.uuid4())
    headers = {"MCP-Protocol-Version": PROTOCOL_VERSION, "Mcp-Method": method}
    if name is not None:
        headers["Mcp-Name"] = name

    payload = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
    response = httpx.post(BASE_URL, json=payload, headers=headers, timeout=10.0)
    print(f"{method} -> served by {response.headers.get('x-served-by')}")
    response.raise_for_status()
    return response.json()


def demo_discover():
    result = call("server/discover", {"_meta": base_meta()})
    print(result["result"])


def demo_github_login():
    params = {"name": "github_login", "arguments": {}, "_meta": base_meta()}
    first = call("tools/call", params, name="github_login")
    result = first["result"]
    assert result["resultType"] == "input_required"

    retry_params = {
        "name": "github_login",
        "arguments": {},
        "inputResponses": {"github_login": {"action": "accept", "content": {"name": "octocat"}}},
        "requestState": result["requestState"],
        "_meta": base_meta(),
    }
    second = call("tools/call", retry_params, name="github_login")
    print(second["result"]["content"][0]["text"])


def demo_ask_llm():
    arguments = {"question": "What is the capital of France?"}
    first = call("tools/call", {"name": "ask_llm", "arguments": arguments, "_meta": base_meta()}, name="ask_llm")
    result = first["result"]
    assert result["resultType"] == "input_required"

    retry_params = {
        "name": "ask_llm",
        "arguments": arguments,
        "inputResponses": {
            "llm_response": {
                "role": "assistant",
                "content": {"type": "text", "text": "The capital of France is Paris."},
                "model": "demo-model",
                "stopReason": "endTurn",
            }
        },
        "requestState": result["requestState"],
        "_meta": base_meta(),
    }
    second = call("tools/call", retry_params, name="ask_llm")
    print(second["result"]["content"][0]["text"])


if __name__ == "__main__":
    demo_discover()
    demo_github_login()
    demo_ask_llm()
