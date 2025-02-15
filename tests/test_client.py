import sys

from mcp_agent.client import MCPClient


def test_client_round_trip_with_server_subprocess():
    with MCPClient([sys.executable, "-m", "mcp_agent"]) as client:
        info = client.initialize()
        assert info["capabilities"]["tools"]["listChanged"] is False
        names = {tool["name"] for tool in client.list_tools()}
        assert "calculator" in names
        assert client.call_tool_text("calculator", {"expression": "(2 + 3) * 4"}) == "20"
        assert "words" in client.call_tool_text("text_stats", {"text": "one two two"})
