from mcp_agent.agent import ScriptedPlanner, ToolAgent


class FakeClient:
    def __init__(self):
        self.calls = []

    def list_tools(self):
        return [{"name": "calculator"}, {"name": "text_stats"}, {"name": "word_frequency"}]

    def call_tool_text(self, name, arguments):
        self.calls.append((name, arguments))
        if name == "calculator":
            return str(eval(arguments["expression"], {"__builtins__": {}}))
        if name == "text_stats":
            words = arguments["text"].split()
            return str({"characters": len(arguments["text"]), "words": len(words), "unique_words": len(set(words))})
        return str([["a", 2]])


def test_agent_runs_calculator_task():
    client = FakeClient()
    result = ToolAgent(client, planner=ScriptedPlanner()).run("calc: 2 * (3 + 4)")
    assert result.answer == "Answer: 14"
    assert client.calls == [("calculator", {"expression": "2 * (3 + 4)"})]
    assert result.trace[-1]["type"] == "final"


def test_agent_runs_text_tasks():
    client = FakeClient()
    result = ToolAgent(client, planner=ScriptedPlanner()).run("count words in: alpha beta beta")
    assert "words" in result.answer
    result = ToolAgent(client, planner=ScriptedPlanner()).run("top words in: a b a")
    assert "a" in result.answer


def test_agent_handles_unknown_and_step_limit():
    class LoopingPlanner:
        def next_action(self, task, history):
            return ("tool", "calculator", {"expression": "1+1"})

    client = FakeClient()
    result = ToolAgent(client, planner=ScriptedPlanner()).run("say hello")
    assert "No tool needed" in result.answer
    limited = ToolAgent(client, planner=LoopingPlanner(), max_steps=3).run("loop")
    assert "step limit" in limited.answer
    assert len(client.calls) == 3
