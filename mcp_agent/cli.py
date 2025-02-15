import argparse
import json
import sys

from .agent import ScriptedPlanner, ToolAgent
from .client import MCPClient


def build_parser():
    parser = argparse.ArgumentParser(description="Talk to the local MCP tool server with the offline agent")
    parser.add_argument("--task", default="calc: (12 + 7) * 3", help="task for the planner")
    parser.add_argument("--list-tools", action="store_true", help="print available tools and exit")
    parser.add_argument("--show-trace", action="store_true", help="print each thought/action step")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    with MCPClient([sys.executable, "-m", "mcp_agent"]) as client:
        client.initialize()
        if args.list_tools:
            for tool in client.list_tools():
                print(f"- {tool['name']}: {tool['description']}")
            return 0
        agent = ToolAgent(client, planner=ScriptedPlanner())
        result = agent.run(args.task)
        if args.show_trace:
            for entry in result.trace:
                print(json.dumps(entry))
        print(result.answer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
