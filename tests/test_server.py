import io

from mcp_agent.protocol import METHOD_NOT_FOUND, PARSE_ERROR, encode_message, make_request
from mcp_agent.server import MCPServer


def test_initialize_and_tools_list():
    server = MCPServer()
    init = server.handle(make_request(1, "initialize", {"protocolVersion": "2025-03-26"}))
    assert init["result"]["serverInfo"]["name"] == "mcp-tool-agent"
    assert init["result"]["capabilities"]["tools"]["listChanged"] is False
    listed = server.handle(make_request(2, "tools/list", {}))["result"]["tools"]
    assert {tool["name"] for tool in listed} == {"calculator", "text_stats", "word_frequency"}


def test_tools_call_and_errors():
    server = MCPServer()
    ok = server.handle(make_request(3, "tools/call", {"name": "calculator", "arguments": {"expression": "3+4"}}))
    assert ok["result"]["content"][0]["text"] == "7"
    missing = server.handle(make_request(4, "nope/method", {}))
    assert missing["error"]["code"] == METHOD_NOT_FOUND
    bad = server.handle(make_request(5, "tools/call", {"name": "calculator", "arguments": {}}))
    assert bad["error"]["code"] == -32602
    assert server.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None


def test_serve_stdio_loop():
    server = MCPServer()
    lines = encode_message(make_request(1, "ping", {})) + "\n" + "{bad json\n" + encode_message(make_request(2, "tools/list", {})) + "\n"
    out = io.StringIO()
    server.serve(stdin=io.StringIO(lines), stdout=out)
    responses = out.getvalue().strip().splitlines()
    assert len(responses) == 3
    assert '"id":1' in responses[0] and '"result":{}' in responses[0]
    assert str(PARSE_ERROR) in responses[1]
    assert '"id":2' in responses[2]
