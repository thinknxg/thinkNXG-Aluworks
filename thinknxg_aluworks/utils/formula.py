"""Safe formula evaluator for configurator rules.

No eval(): formulas are parsed with `ast` and only a small whitelist of node types is executed.
Allowed: numbers, variables, + - * / // % **, comparisons, and / or / not, `a if cond else b`, and the
functions min, max, abs, ceil, floor, round, sqrt. No attributes, subscripts, strings, lambdas or other calls.
"""

import ast
import math
import operator

MAX_LENGTH = 300
MAX_NODES = 120
MAX_EXPONENT = 6


class FormulaError(ValueError):
	pass


def _round(value, digits=0):
	return round(value, int(digits))


FUNCTIONS = {
	"min": min,
	"max": max,
	"abs": abs,
	"ceil": lambda x: float(math.ceil(x)),
	"floor": lambda x: float(math.floor(x)),
	"round": _round,
	"sqrt": math.sqrt,
}
FUNCTION_NAMES = tuple(FUNCTIONS)

_BIN = {
	ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
	ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_CMP = {
	ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
	ast.Eq: operator.eq, ast.NotEq: operator.ne,
}
_ALLOWED_NODES = (
	ast.Expression, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.IfExp, ast.Call, ast.Constant,
	ast.Name, ast.Load, ast.USub, ast.UAdd, ast.Not, ast.And, ast.Or,
) + tuple(_BIN) + tuple(_CMP)


def parse(expr):
	"""Parse and structurally validate `expr`; returns the AST body or raises FormulaError."""
	if not isinstance(expr, str) or not expr.strip():
		raise FormulaError("Formula is empty")
	if len(expr) > MAX_LENGTH:
		raise FormulaError(f"Formula is longer than {MAX_LENGTH} characters")
	try:
		tree = ast.parse(expr.strip(), mode="eval")
	except SyntaxError as exc:
		raise FormulaError(f"Syntax error in formula: {exc.msg}") from None
	nodes = list(ast.walk(tree))
	if len(nodes) > MAX_NODES:
		raise FormulaError("Formula is too complex")
	for node in nodes:
		if not isinstance(node, _ALLOWED_NODES):
			raise FormulaError(f"{type(node).__name__} is not allowed in a formula")
		if isinstance(node, ast.Constant) and (isinstance(node.value, bool) or not isinstance(node.value, (int, float))):
			if not isinstance(node.value, bool):
				raise FormulaError("Only numbers are allowed as constants")
		if isinstance(node, ast.Call):
			if not isinstance(node.func, ast.Name) or node.func.id not in FUNCTIONS:
				raise FormulaError("Only these functions are allowed: " + ", ".join(FUNCTION_NAMES))
			if node.keywords:
				raise FormulaError("Keyword arguments are not allowed")
	return tree.body


def names_used(expr):
	"""Variable names referenced by a formula (function names excluded)."""
	body = parse(expr)
	funcs = {id(n.func) for n in ast.walk(body) if isinstance(n, ast.Call)}
	return {n.id for n in ast.walk(body) if isinstance(n, ast.Name) and id(n) not in funcs}


def validate(expr, allowed_names):
	"""List of problems with a formula (empty list = valid)."""
	try:
		used = names_used(expr)
	except FormulaError as exc:
		return [str(exc)]
	unknown = sorted(used - set(allowed_names))
	return [f"Unknown variable {n}" for n in unknown]


def _num(value):
	if isinstance(value, bool):
		return 1.0 if value else 0.0
	if not isinstance(value, (int, float)):
		raise FormulaError("Formula did not produce a number")
	if not math.isfinite(value):
		raise FormulaError("Formula result is not a finite number")
	return float(value)


def _eval(node, variables):
	if isinstance(node, ast.Constant):
		return node.value
	if isinstance(node, ast.Name):
		if node.id not in variables:
			raise FormulaError(f"Unknown variable {node.id}")
		return variables[node.id]
	if isinstance(node, ast.UnaryOp):
		v = _eval(node.operand, variables)
		if isinstance(node.op, ast.Not):
			return not v
		return -v if isinstance(node.op, ast.USub) else +v
	if isinstance(node, ast.BinOp):
		a, b = _eval(node.left, variables), _eval(node.right, variables)
		if isinstance(node.op, ast.Pow):
			if abs(b) > MAX_EXPONENT or abs(a) > 1e6:
				raise FormulaError("Exponent too large")
		try:
			return _BIN[type(node.op)](a, b)
		except ZeroDivisionError:
			raise FormulaError("Division by zero") from None
		except (OverflowError, ValueError) as exc:
			raise FormulaError(str(exc)) from None
	if isinstance(node, ast.BoolOp):
		values = (_eval(v, variables) for v in node.values)
		return all(values) if isinstance(node.op, ast.And) else any(values)
	if isinstance(node, ast.Compare):
		left = _eval(node.left, variables)
		for op, comparator in zip(node.ops, node.comparators):
			right = _eval(comparator, variables)
			if not _CMP[type(op)](left, right):
				return False
			left = right
		return True
	if isinstance(node, ast.IfExp):
		return _eval(node.body if _eval(node.test, variables) else node.orelse, variables)
	if isinstance(node, ast.Call):
		args = [_eval(a, variables) for a in node.args]
		try:
			return FUNCTIONS[node.func.id](*args)
		except (TypeError, ValueError, OverflowError) as exc:
			raise FormulaError(f"{node.func.id}(): {exc}") from None
	raise FormulaError(f"{type(node).__name__} is not allowed in a formula")


def evaluate(expr, variables):
	"""Evaluate to a float. Raises FormulaError for anything wrong."""
	return _num(_eval(parse(expr), variables or {}))


def evaluate_condition(expr, variables):
	"""Evaluate to a bool; an empty expression is True."""
	if expr is None or not str(expr).strip():
		return True
	return bool(_eval(parse(expr), variables or {}))
