"""Synchronous stdio client for the MCP server."""
import subprocess
import sys

from .protocol import (
    JsonRpcError,
    decode_message,
    encode_message,
    make_request,
)


class MCPClient:
    """Spawn a server subprocess and exchange newline-delimited JSON-RPC messages."""

    def __init__(self, command=None):
        self.command = list(command or [sys.executable, "-m", "mcp_agent"])
        self.process = None
        self._next_id = 0

    def start(self):
        self.process = subprocess.Popen(
            self.command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        return self

    def __enter__(self):
        return self.start()

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def close(self):
        if self.process is None:
            return
        if self.process.stdin:
            self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except Exception:
            self.process.kill()
        self.process = None

    def _request(self, method, params=None):
        if self.process is None:
            raise RuntimeError("client is not started")
        self._next_id += 1
        request_id = self._next_id
        payload = encode_message(make_request(request_id, method, params))
        self.process.stdin.write(payload + "\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError("server closed the connection")
        message = decode_message(line)
        if message.get("id") != request_id:
            raise RuntimeError("response id mismatch")
        if "error" in message:
            err = message["error"]
            raise JsonRpcError(err.get("code", -32603), err.get("message", "unknown error"), err.get("data"))
        return message["result"]

    def initialize(self, protocol_version="2025-03-26"):
        return self._request("initialize", {
            "protocolVersion": protocol_version,
            "capabilities": {},
            "clientInfo": {"name": "mcp-tool-agent", "version": "0.1.0"},
        })

    def list_tools(self):
        return self._request("tools/list", {})["tools"]

    def call_tool(self, name, arguments=None):
        return self._request("tools/call", {"name": name, "arguments": arguments or {}})

    def call_tool_text(self, name, arguments=None):
        result = self.call_tool(name, arguments)
        parts = [part.get("text", "") for part in result.get("content", []) if part.get("type") == "text"]
        return "\n".join(parts)
