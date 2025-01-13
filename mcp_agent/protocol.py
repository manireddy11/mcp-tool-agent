"""Minimal JSON-RPC 2.0 helpers for the MCP stdio transport."""
import json

JSONRPC_VERSION = "2.0"

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603


class JsonRpcError(Exception):
    """Error carrying a JSON-RPC error code and message."""

    def __init__(self, code, message, data=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data

    def to_dict(self):
        payload = {"code": self.code, "message": self.message}
        if self.data is not None:
            payload["data"] = self.data
        return payload


def make_request(request_id, method, params=None):
    message = {"jsonrpc": JSONRPC_VERSION, "id": request_id, "method": method}
    if params is not None:
        message["params"] = params
    return message


def make_notification(method, params=None):
    message = {"jsonrpc": JSONRPC_VERSION, "method": method}
    if params is not None:
        message["params"] = params
    return message


def make_response(request_id, result):
    return {"jsonrpc": JSONRPC_VERSION, "id": request_id, "result": result}


def make_error(request_id, code, message, data=None):
    error = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return {"jsonrpc": JSONRPC_VERSION, "id": request_id, "error": error}


def encode_message(message):
    """Serialize a message as compact JSON without trailing newline."""
    return json.dumps(message, separators=(",", ":"))

def decode_message(line):
    """Parse one newline-delimited JSON-RPC message and validate its shape."""
    try:
        message = json.loads(line)
    except (TypeError, ValueError) as exc:
        raise JsonRpcError(PARSE_ERROR, f"invalid JSON: {exc}") from exc
    if not isinstance(message, dict) or message.get("jsonrpc") != JSONRPC_VERSION:
        raise JsonRpcError(INVALID_REQUEST, "not a JSON-RPC 2.0 object")
    if "method" in message:
        if not isinstance(message["method"], str):
            raise JsonRpcError(INVALID_REQUEST, "method must be a string")
    elif "result" not in message and "error" not in message:
        raise JsonRpcError(INVALID_REQUEST, "response needs result or error")
    return message


def error_from_exception(request_id, exc):
    """Convert an exception raised by a handler into a response envelope."""
    if isinstance(exc, JsonRpcError):
        return make_error(request_id, exc.code, exc.message, exc.data)
    return make_error(request_id, INTERNAL_ERROR, str(exc))
