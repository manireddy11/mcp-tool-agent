import pytest

from mcp_agent.tools import calculator, call_tool, text_stats, word_frequency


def test_calculator_precedence_and_unary():
    assert calculator("2 + 3 * 4") == 14
    assert calculator("-(2 + 3) * 2") == -10
    assert abs(calculator("7 / 2") - 3.5) < 1e-9


def test_calculator_rejects_unsafe_input():
    for expression in ["__import__('os')", "2 ** 100000", "open('x')"]:
        with pytest.raises(ValueError):
            calculator(expression)


def test_text_tools():
    stats = text_stats("Hello hello, world!")
    assert stats["words"] == 3 and stats["unique_words"] == 2
    assert stats["characters"] == len("Hello hello, world!")
    assert word_frequency("a b a c a b", top_k=2) == [["a", 3], ["b", 2]]


def test_call_tool_dispatch():
    assert call_tool("calculator", {"expression": "6 * 7"}) == 42
    with pytest.raises(KeyError):
        call_tool("missing", {})
    with pytest.raises(TypeError):
        call_tool("calculator", {})
