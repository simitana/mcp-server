from dataclasses import dataclass

from .errors import McpError


@dataclass
class ToolOutcome:
    kind: str
    result: dict | None = None
    input_requests: dict | None = None
    required_capability: str | None = None


def final_result(text: str) -> ToolOutcome:
    return ToolOutcome(kind="final", result={"content": [{"type": "text", "text": text}], "isError": False})


def input_required(input_requests: dict, capability: str) -> ToolOutcome:
    return ToolOutcome(kind="input_required", input_requests=input_requests, required_capability=capability)


def github_login_handler(arguments: dict, input_responses: dict | None) -> ToolOutcome:
    if input_responses and "github_login" in input_responses:
        content = input_responses["github_login"].get("content", {})
        username = content.get("name")
        if not username:
            return input_required(_github_login_request(), "elicitation")
        return final_result(f"Fetched GitHub profile for {username}: https://github.com/{username}")

    return input_required(_github_login_request(), "elicitation")


def _github_login_request() -> dict:
    return {
        "github_login": {
            "method": "elicitation/create",
            "params": {
                "mode": "form",
                "message": "Please provide your GitHub username",
                "requestedSchema": {
                    "type": "object",
                    "properties": {"name": {"type": "string"}},
                    "required": ["name"],
                },
            },
        }
    }


def ask_llm_handler(arguments: dict, input_responses: dict | None) -> ToolOutcome:
    question = arguments.get("question")
    if not question:
        raise McpError(-32602, "arguments.question is required")

    if input_responses and "llm_response" in input_responses:
        content = input_responses["llm_response"].get("content", {})
        answer = content.get("text")
        if not answer:
            return input_required(_ask_llm_request(question), "sampling")
        return final_result(answer)

    return input_required(_ask_llm_request(question), "sampling")


def _ask_llm_request(question: str) -> dict:
    return {
        "llm_response": {
            "method": "sampling/createMessage",
            "params": {
                "messages": [{"role": "user", "content": {"type": "text", "text": question}}],
                "systemPrompt": "You are a helpful assistant.",
                "maxTokens": 200,
            },
        }
    }


TOOLS = {
    "github_login": github_login_handler,
    "ask_llm": ask_llm_handler,
}

TOOL_DEFINITIONS = [
    {
        "name": "github_login",
        "description": "Elicits a GitHub username from the user and returns their profile URL.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "ask_llm",
        "description": "Delegates a question to the client's LLM via sampling and returns its answer.",
        "inputSchema": {
            "type": "object",
            "properties": {"question": {"type": "string"}},
            "required": ["question"],
            "additionalProperties": False,
        },
    },
]
