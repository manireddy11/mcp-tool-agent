"""Stdio JSON-RPC server exposing the built-in tools."""
import sys

from .protocol import (
    INVALID_PARAMS,
    METHOD_NOT_FOUND,
    JsonRpcError,
    decode_message,
    encode_message,
    error_from_exception,
    make_error,
    make_response,
)
from .tools import TOOL_SPECS, call_tool

SERVER_NAME = "mcp-tool-agent"
SERVER_VERSION = "0.1.0"
SUPPORTED_PROTOCOLS = ["2025-03-26"]


class MCPServer:
    """Process JSON-RPC requests for initialize, tools/list and tools/call."""

    def __init__(self, name=SERVER_NAME, version=SERVER_VERSION):
        self.name = name
        self.version = version

    def handle(self, message):
        """Handle a decoded request and return a response dict (None for notifications)."""
        method = message.get("method")
        request_id = message.get("id")
        if isinstance(method, str) and method.startswith("notifications/"):
            return None
        try:
            result = self.dispatch(method, message.get("params") or {})
        except Exception as exc:
            if request_id is None:
                return None
            return error_from_exception(request_id, exc)
        if request_id is None:
            return None
        return make_response(request_id, result)

    def dispatch(self, method, params):
        if not isinstance(params, dict):
            raise JsonRpcError(INVALID_PARAMS, "params must be an object")
        if method == "initialize":
            requested = params.get("protocolVersion") or SUPPORTED_PROTOCOLS[0]
            return {
                "protocolVersion": requested,
                "serverInfo": {"name": self.name, "version": self.version},
                "capabilities": {"tools": {"listChanged": False}},
            }
        if method == "ping":
            return {}
        if method == "tools/list":
            return {"tools": TOOL_SPECS}
        if method == "tools/call":
            name = params.get("name")
            arguments = params.get("arguments") or {}
            if not isinstance(name, str) or not isinstance(arguments, dict):
                raise JsonRpcError(INVALID_PARAMS, "tools/call needs string name and object arguments")
            try:
                output = call_tool(name, arguments)
            except (KeyError, TypeError, ValueError) as exc:
                raise JsonRpcError(INVALID_PARAMS, str(exc)) from exc
            return {"content": [{"type": "text", "text": str(output)}], "isError": False}
        raise JsonRpcError(METHOD_NOT_FOUND, f"unknown method: {method}")

    def serve(self, stdin=None, stdout=None):
        """Read newline-delimited requests until EOF and write responses."""
        stdin = stdin or sys.stdin
        stdout = stdout or sys.stdout
        for line in stdin:
            line = line.strip()
            if not line:
                continue
            try:
                message = decode_message(line)
                response = self.handle(message)
            except JsonRpcError as exc:
                response = make_error(None, exc.code, exc.message, exc.data)
            if response is not None:
                stdout.write(encode_message(response) + "\n")
                stdout.flush()
        return 0


def main():
    return MCPServer().serve()


if __name__ == "__main__":
    raise SystemExit(main())
