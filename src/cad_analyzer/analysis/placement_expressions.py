"""Evaluate a bounded subset of native millimetre placement expressions.

Only evaluated parameter values and explicitly supported arithmetic/functions
are used. No eval, attribute access, indexing or arbitrary Python execution.
This recovers default placement, not symbolic native dependencies.
"""
import ast
import math
import operator
import re


class ExpressionError(ValueError):
    """The native expression cannot be evaluated within the supported subset."""


def evaluate(value, parameters):
    """Return a finite numeric placement using evaluated native parameters."""
    if type(value) in (int, float) and math.isfinite(value):
        return value
    if not isinstance(value, str) or len(value) > 12000:
        raise ExpressionError("Unsupported placement expression")
    text = re.sub(r"(?<=\d)\s+mm\b", "", value)
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise ExpressionError("Unsupported native expression syntax") from exc
    if sum(1 for _ in ast.walk(tree)) > 3000:
        raise ExpressionError("Expression too complex")

    ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
    }
    funcs = {"min": min, "max": max, "floor": math.floor, "round": round}

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.Name) and node.id in parameters:
            parameter = parameters[node.id]
            if (
                parameter.get("error")
                or parameter.get("unit") not in ("mm", "")
                or type(parameter.get("value")) not in (int, float)
            ):
                raise ExpressionError("Unresolved or unsupported parameter")
            return parameter["value"]
        if isinstance(node, ast.UnaryOp) and type(node.op) in (ast.USub, ast.UAdd):
            operand = visit(node.operand)
            return -operand if isinstance(node.op, ast.USub) else operand
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            return ops[type(node.op)](visit(node.left), visit(node.right))
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in funcs
            and not node.keywords
        ):
            args = [visit(argument) for argument in node.args]
            if node.func.id == "round":
                if (
                    len(args) != 1
                    or abs(abs(args[0] - math.trunc(args[0])) - 0.5) < 1e-10
                ):
                    raise ExpressionError("Ambiguous native rounding")
            if node.func.id == "floor" and len(args) != 1:
                raise ExpressionError("Invalid floor")
            return funcs[node.func.id](*args)
        raise ExpressionError("Unsupported native expression operation")

    try:
        result = visit(tree.body)
        if not math.isfinite(result):
            raise ExpressionError("Nonfinite placement")
        return result
    except (ArithmeticError, TypeError) as exc:
        raise ExpressionError("Invalid placement arithmetic") from exc
