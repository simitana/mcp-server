# mcp-server

A stateless Model Context Protocol server implementing the current
[Multi Round-Trip Requests (MRTR)](https://modelcontextprotocol.io/specification/draft/basic/patterns/mrtr)
pattern from the MCP specification (`2026-07-28`), fronted by nginx and running
two independent Python replicas behind a single Docker Compose stack.

## Why this exists

MRTR replaced server-initiated requests (`roots/list`, `sampling/createMessage`,
`elicitation/create`) with a request/retry pattern: instead of the server
pushing a request to the client mid-flight, it returns an `InputRequiredResult`
and the client retries the original call with the answer attached. The whole
point is that servers no longer need a shared session store to keep track of
"what was I waiting for" — that context travels with the client as a signed,
opaque `requestState` blob.

This project exists to prove that property concretely: two independent
FastAPI processes (`mcp-a`, `mcp-b`) sit behind nginx with no shared database,
cache, or sticky sessions. A `tools/call` can hit `mcp-a`, ask for elicitation,
and the retry can land on `mcp-b` — the request still completes correctly
because all the state it needs is HMAC-signed inside `requestState` itself.

## Architecture

```
                     ┌────────────┐
   client ──POST /mcp▶│   nginx    │
                     └─────┬──────┘
                round robin│
                ┌──────────┴──────────┐
                ▼                     ▼
          ┌───────────┐         ┌───────────┐
          │  mcp-a     │         │  mcp-b     │
          │ (FastAPI)  │         │ (FastAPI)  │
          └───────────┘         └───────────┘
```

Both replicas share only one thing: `MCP_STATE_SECRET`, the HMAC key used to
sign and verify `requestState`. Nothing else is shared, no sticky sessions
required.

## Protocol implementation

- Transport: [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http),
  single `POST /mcp` endpoint, JSON responses only (no SSE).
- Every request is validated against `_meta.io.modelcontextprotocol/protocolVersion`
  and `_meta.io.modelcontextprotocol/clientCapabilities`, and cross-checked
  against the `MCP-Protocol-Version` / `Mcp-Method` / `Mcp-Name` headers.
- Methods implemented: `server/discover`, `tools/list`, `tools/call`.
- Two demo tools exercise both MRTR-eligible client capabilities:
  - `github_login` — requires `elicitation/create` to ask for a GitHub username.
  - `ask_llm` — requires `sampling/createMessage` to delegate a question to the
    client's LLM.

### The `requestState` token

When a tool needs more input, the server returns:

```json
{
  "resultType": "input_required",
  "inputRequests": { "...": "..." },
  "requestState": "<base64url-payload>.<base64url-hmac-sha256>"
}
```

The payload embeds the tool name, a SHA-256 digest of the original arguments,
the requesting principal, and an expiry timestamp. On retry, the server
recomputes the HMAC, rejects tampered or expired tokens, and rejects state
that doesn't match the tool/arguments/principal of the retried call — this is
the integrity, replay, and binding protection the spec requires for any
`requestState` that influences business logic.

## Running it

```bash
cp .env.example .env
# edit .env and set MCP_STATE_SECRET to a long random value
docker compose up --build
```

The MCP endpoint is now available at `http://localhost:8080/mcp`.

## Trying the MRTR round trip

```bash
cd client
pip install -r requirements.txt
python demo.py
```

The demo calls `server/discover`, then runs the full request → `input_required`
→ retry flow for both `github_login` and `ask_llm`, printing which replica
(`mcp-a` or `mcp-b`) served each hop via the `X-Served-By` response header —
this is what demonstrates that the retry does not need to land on the same
instance as the original request.

## Layout

```
mcp-server/
├── docker-compose.yml
├── server/            FastAPI MCP server (stateless, MRTR-capable)
│   └── app/
│       ├── main.py        HTTP entrypoint
│       ├── protocol.py     JSON-RPC dispatch
│       ├── meta.py         _meta / capability negotiation
│       ├── headers.py      Streamable HTTP header validation
│       ├── state.py        signed requestState (the MRTR core)
│       └── tools.py        github_login / ask_llm demo tools
├── nginx/              reverse proxy, round robin across replicas
└── client/             demo.py — full MRTR round trip over HTTP
```
