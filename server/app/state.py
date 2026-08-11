import base64
import hashlib
import hmac
import json
import time

from .config import STATE_SECRET, STATE_TTL_SECONDS


class StateError(Exception):
    pass


def _b64encode(raw: bytes) -> bytes:
    return base64.urlsafe_b64encode(raw).rstrip(b"=")


def _b64decode(value: bytes) -> bytes:
    padded = value + b"=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(padded)


def _digest_arguments(arguments: dict) -> str:
    canonical = json.dumps(arguments, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def sign_state(tool: str, arguments: dict, principal: str) -> str:
    payload = {
        "tool": tool,
        "args_digest": _digest_arguments(arguments),
        "principal": principal,
        "exp": int(time.time()) + STATE_TTL_SECONDS,
    }
    body = _b64encode(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    signature = hmac.new(STATE_SECRET.encode("utf-8"), body, hashlib.sha256).digest()
    return (body + b"." + _b64encode(signature)).decode("ascii")


def verify_state(token: str, tool: str, arguments: dict, principal: str) -> dict:
    try:
        body, signature = token.encode("ascii").split(b".")
    except ValueError:
        raise StateError("malformed requestState")

    expected_signature = hmac.new(STATE_SECRET.encode("utf-8"), body, hashlib.sha256).digest()
    if not hmac.compare_digest(signature, _b64encode(expected_signature)):
        raise StateError("requestState signature is invalid")

    payload = json.loads(_b64decode(body))

    if payload["exp"] < int(time.time()):
        raise StateError("requestState has expired")
    if payload["tool"] != tool:
        raise StateError("requestState does not match the retried tool")
    if payload["args_digest"] != _digest_arguments(arguments):
        raise StateError("requestState does not match the retried arguments")
    if payload["principal"] != principal:
        raise StateError("requestState does not match the requesting principal")

    return payload
