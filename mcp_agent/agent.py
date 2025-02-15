"""ReAct-style tool-calling agent loop with an offline deterministic planner."""
import re
from dataclasses import dataclass, field

MATH_RE = re.compile(r"([0-9+\-*/().\s]+)")
TEXT_RE = re.compile(r"count words in:\s*(.+)$", re.IGNORECASE)
FREQ_RE = re.compile(r"top words in:\s*(.+)$", re.IGNORECASE)


@dataclass
class AgentResult:
    answer: str
    trace: list = field(default_factory=list)


class ScriptedPlanner:
    """Deterministic planner that turns simple tasks into tool calls.

    It stands in for an LLM planner so the agent loop can be tested offline.
    """

    def next_action(self, task, history):
        tool_used = any(item.get("type") == "tool" for item in history)
        last_tool = [item for item in history if item.get("type") == "tool"]
        if tool_used and task.startswith("calc:"):
            return ("final", f"Answer: {last_tool[-1]['observation']}")
        if tool_used and task.lower().startswith("count words in:"):
            return ("final", f"Stats: {last_tool[-1]['observation']}")
        if tool_used and task.lower().startswith("top words in:"):
            return ("final", f"Frequent words: {last_tool[-1]['observation']}")
        if task.startswith("calc:"):
            expression = task[len("calc:"):].strip()
            if not MATH_RE.fullmatch(expression) or not re.search(r"[0-9]", expression):
                return ("final", "I can only solve arithmetic expressions.")
            return ("tool", "calculator", {"expression": expression})
        match = TEXT_RE.search(task)
        if match:
            return ("tool", "text_stats", {"text": match.group(1).strip()})
        match = FREQ_RE.search(task)
        if match:
            return ("tool", "word_frequency", {"text": match.group(1).strip(), "top_k": 3})
        return ("final", "No tool needed; I do not know how to help with that task.")


class ToolAgent:
    """Execute a plan-act-observe loop against any MCP-like client."""

    def __init__(self, client, planner=None, max_steps=6):
        self.client = client
        self.planner = planner or ScriptedPlanner()
        self.max_steps = max_steps

    def run(self, task):
        trace = []
        available = {tool["name"] for tool in self.client.list_tools()}
        for step in range(1, self.max_steps + 1):
            action = self.planner.next_action(task, trace)
            kind = action[0]
            if kind == "final":
                trace.append({"step": step, "type": "final", "answer": action[1]})
                return AgentResult(answer=action[1], trace=trace)
            if kind != "tool":
                raise ValueError(f"unknown action kind: {kind}")
            _, tool_name, arguments = action
            if tool_name not in available:
                observation = f"error: tool {tool_name} is not available"
            else:
                try:
                    observation = self.client.call_tool_text(tool_name, arguments)
                except Exception as exc:
                    observation = f"error: {exc}"
            trace.append({
                "step": step,
                "type": "tool",
                "tool": tool_name,
                "arguments": arguments,
                "observation": observation,
            })
        trace.append({"step": self.max_steps + 1, "type": "final", "answer": "Stopped: step limit reached."})
        return AgentResult(answer="Stopped: step limit reached.", trace=trace)
