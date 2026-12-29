import ast
import math
import operator

from pydantic import BaseModel, Field

from agent.tools.tool import Tool

# We never call eval() on what the model sends: that would let it run any
# Python code. Instead we parse the expression into a tree and only walk the
# parts we allow: numbers, + - * / // % **, and a few math functions.
OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

FUNCTIONS = {
    "sqrt": math.sqrt,
    "abs": abs,
    "round": round,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "radians": math.radians,
    "degrees": math.degrees,
    "floor": math.floor,
    "ceil": math.ceil,
    "factorial": math.factorial,
}

CONSTANTS = {"pi": math.pi, "e": math.e}

# Stops expressions like 9**9**9 or factorial(10**6) from freezing the server.
MAX_EXPONENT = 1000
MAX_FACTORIAL = 1000


class CalculatorArgs(BaseModel):
    expression: str = Field(
        min_length=1,
        max_length=500,
        description="A math expression, like '(12.5 * 4) / 3' or 'sqrt(2) * pi'. "
        "Operators: + - * / // % **. Functions: " + ", ".join(FUNCTIONS) + ". "
        "Constants: pi, e. Trig functions use radians.",
    )


def evaluate(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return evaluate(node.body)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.Name) and node.id in CONSTANTS:
        return CONSTANTS[node.id]
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](evaluate(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        left, right = evaluate(node.left), evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise ValueError(f"exponent too large (max {MAX_EXPONENT})")
        return OPERATORS[type(node.op)](left, right)
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in FUNCTIONS
        and not node.keywords
    ):
        values = [evaluate(arg) for arg in node.args]
        if node.func.id == "factorial" and values and abs(values[0]) > MAX_FACTORIAL:
            raise ValueError(f"factorial too large (max {MAX_FACTORIAL})")
        return FUNCTIONS[node.func.id](*values)
    raise ValueError(f"not allowed: {ast.unparse(node)!r}")


def calculate(args: CalculatorArgs) -> str:
    try:
        tree = ast.parse(args.expression.replace("^", "**"), mode="eval")
    except SyntaxError:
        return f"Could not read the expression {args.expression!r}."
    try:
        result = evaluate(tree)
    except ZeroDivisionError:
        return "Division by zero."
    except (ValueError, TypeError, OverflowError) as error:
        return f"Could not calculate {args.expression!r}: {error}"
    # Drop float noise like 0.30000000000000004 and show 4.0 as 4.
    if isinstance(result, float):
        result = round(result, 12)
        if result.is_integer():
            result = int(result)
    return f"{args.expression} = {result}"


calculator_tool = Tool(
    name="calculate",
    description="Evaluate a math expression exactly. Use it for any arithmetic "
    "instead of working it out yourself.",
    args=CalculatorArgs,
    execute=calculate,
)
