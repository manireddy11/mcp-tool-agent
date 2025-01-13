"""Built-in tools exposed by the demo MCP server."""
import ast
import operator
from collections import Counter

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
MAX_EXPONENT = 100


def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise ValueError("exponent too large")
        return _BIN_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("unsupported expression")


def calculator(expression):
    """Evaluate a basic arithmetic expression safely using the ast module."""
    try:
        tree = ast.parse(str(expression), mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"invalid expression: {exc}") from exc
    return _eval_node(tree)


def text_stats(text):
    """Return character, word and unique-word statistics for a piece of text."""
    words = [token.strip(".,!?;:").lower() for token in str(text).split()]
    words = [word for word in words if word]
    return {
        "characters": len(str(text)),
        "words": len(words),
        "unique_words": len(set(words)),
        "average_word_length": round(sum(len(w) for w in words) / len(words), 2) if words else 0.0,
    }


def word_frequency(text, top_k=5):
    """Return the most common words as a list of [word, count] pairs."""
    words = [token.strip(".,!?;:").lower() for token in str(text).split()]
    counts = Counter(word for word in words if word)
    return [[word, count] for word, count in counts.most_common(int(top_k))]


TOOL_SPECS = [
    {
        "name": "calculator",
        "description": "Evaluate a basic arithmetic expression (+, -, *, /, //, %, **).",
        "inputSchema": {
            "type": "object",
            "properties": {"expression": {"type": "string"}},
            "required": ["expression"],
        },
    },
    {
        "name": "text_stats",
        "description": "Compute word/character statistics for a text.",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
    },
    {
        "name": "word_frequency",
        "description": "Return the most frequent words in a text.",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string"}, "top_k": {"type": "integer"}},
            "required": ["text"],
        },
    },
]

TOOL_HANDLERS = {
    "calculator": calculator,
    "text_stats": text_stats,
    "word_frequency": word_frequency,
}


def call_tool(name, arguments):
    """Dispatch a tool call by name and return its result."""
    if not isinstance(arguments, dict):
        raise ValueError("arguments must be an object")
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        raise KeyError(f"unknown tool: {name}")
    return handler(**arguments)
