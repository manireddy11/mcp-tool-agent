# MCP Tool Agent

A small Model Context Protocol (MCP) style stdio server plus a ReAct-style tool-calling agent,
implemented with the Python standard library only.

## Features

- **JSON-RPC 2.0 helpers** (`mcp_agent/protocol.py`) with spec error codes and validation
- **MCP server** (`mcp_agent/server.py`): `initialize`, `ping`, `tools/list`, `tools/call`, newline-delimited stdio transport
- **Built-in tools** (`mcp_agent/tools.py`): safe AST `calculator`, `text_stats`, `word_frequency`
- **Client** (`mcp_agent/client.py`): launches the server subprocess and performs request/response calls
- **Agent** (`mcp_agent/agent.py`): plan -> act -> observe loop with a deterministic offline planner

## Quickstart

```bash
python -m mcp_agent.cli --list-tools
python -m mcp_agent.cli --task "calc: (12 + 7) * 3" --show-trace
python -m mcp_agent.cli --task "count words in: tool calling agents are fun"
pytest -q
```

Run the server directly (newline-delimited JSON-RPC on stdio):

```bash
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' | python -m mcp_agent
```

## Example trace

```
{"step": 1, "type": "tool", "tool": "calculator", "arguments": {"expression": "(12 + 7) * 3"}, "observation": "57"}
{"step": 2, "type": "final", "answer": "Answer: 57"}
```

`ScriptedPlanner` is intentionally offline so tests are deterministic. Swap it for an LLM planner
that emits the same `("tool", name, arguments)` / `("final", answer)` actions to connect a model.

## Layout

```
mcp_agent/protocol.py   JSON-RPC 2.0 helpers
mcp_agent/tools.py      tool implementations and schemas
mcp_agent/server.py     server dispatch and stdio loop
mcp_agent/client.py     stdio client
mcp_agent/agent.py      ReAct-style agent loop
mcp_agent/cli.py        CLI demo
tests/                  protocol, tools, server, client and agent tests
```
