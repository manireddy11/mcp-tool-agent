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
