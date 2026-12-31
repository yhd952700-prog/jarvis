"""唯一安全数学求值出口（simpleeval 权威，2026-12-19 全球扩展第七批分片 A）。

此前两处手写 AST 求值器并存（ai/tools/builtin.CalculatorTool 与
mcp_client/reference_server.calculate），且手写版无幂塔/乘法上限
（``9**9**9`` 可挂死进程）。本模块以已锁成熟库 simpleeval
（MIT，requirements 锁定 1.0.8）为唯一求值权威：解析、运算符分派、
safe_power/safe_mult 上限均归 simpleeval；本模块只钉产品契约——
只许算术运算符、数字常量（bool 不算数字）、调用方给定的常数与
函数，属性/下标/比较/布尔/条件表达式/关键字参数一律拒绝。
"""

from __future__ import annotations

import ast
from typing import Any, Callable, Mapping

from simpleeval import DEFAULT_OPERATORS, InvalidExpression, SimpleEval

_ARITHMETIC_OPERATORS = {
    op: DEFAULT_OPERATORS[op]
    for op in (
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.FloorDiv,
        ast.Mod,
        ast.Pow,
        ast.UAdd,
        ast.USub,
    )
}


class _MathEval(SimpleEval):
    """simpleeval 收紧到纯数学契约：其余节点形态一律拒绝。"""

    def __init__(self, *args: Any, allow_complex: bool = True, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._allow_complex = allow_complex

    def _eval_constant(self, node: ast.Constant) -> Any:
        value = node.value
        if isinstance(value, bool) or not isinstance(
            value, (int, float, complex)
        ):
            raise InvalidExpression(
                f"Unsupported constant type: {type(value).__name__}"
            )
        if isinstance(value, complex) and not self._allow_complex:
            raise InvalidExpression("Complex numbers are not allowed")
        return value

    def _eval_name(self, node: ast.Name) -> Any:
        # 只认调用方常数；函数名裸用、True/False/None 默认名均拒绝。
        if node.id in self.names:
            return self.names[node.id]
        raise InvalidExpression(f"Unknown name: {node.id}")

    def _reject(self, node: ast.AST) -> Any:
        raise InvalidExpression(
            f"Unsupported expression element: {type(node).__name__}"
        )

    _eval_attribute = _reject
    _eval_boolop = _reject
    _eval_compare = _reject
    _eval_formattedvalue = _reject
    _eval_ifexp = _reject
    _eval_index = _reject
    _eval_joinedstr = _reject
    _eval_keyword = _reject
    _eval_slice = _reject
    _eval_subscript = _reject


def evaluate_math_expression(
    expression: str,
    *,
    functions: Mapping[str, Callable[..., Any]] | None = None,
    names: Mapping[str, float] | None = None,
    allow_complex: bool = True,
) -> int | float | complex:
    """求值纯数学表达式；任何拒绝/错误统一抛 ``ValueError``。"""
    if type(expression) is not str:
        raise ValueError("expression must be text")
    if functions is not None and type(functions) is not dict:
        raise ValueError("functions must be a mapping")
    if names is not None and type(names) is not dict:
        raise ValueError("names must be a mapping")
    if type(allow_complex) is not bool:
        raise ValueError("allow_complex must be a boolean")
    expr = expression.strip()
    if not expr:
        raise ValueError("Empty expression")
    if len(expr) > 8192:
        raise ValueError("expression too long")
    evaluator = _MathEval(
        operators=dict(_ARITHMETIC_OPERATORS),
        functions=dict(functions or {}),
        names=dict(names or {}),
        allow_complex=allow_complex,
    )
    try:
        result = evaluator.eval(expr)
    except ZeroDivisionError:
        raise ValueError("Division by zero") from None
    except SyntaxError as exc:
        raise ValueError(f"Syntax error in expression: {exc}") from exc
    except InvalidExpression as exc:
        raise ValueError(f"disallowed expression: {exc}") from exc
    except (ValueError, OverflowError, TypeError) as exc:
        raise ValueError(str(exc)) from exc
    except (RecursionError, MemoryError) as exc:
        # Deeply nested unary/binary chains (``-`` * 499 + ``1`` is
        # inside the gateway's 500-char cap) recurse in the parser
        # and evaluator; the contract is ValueError, never a crash
        # out of the judgement face (dead_code_scan precedent).
        raise ValueError("expression too deeply nested") from exc
    if isinstance(result, bool) or not isinstance(
        result, (int, float, complex)
    ):
        raise ValueError(
            f"disallowed expression: non-numeric result {type(result).__name__}"
        )
    if isinstance(result, complex) and not allow_complex:
        raise ValueError("disallowed expression: complex result")
    return result
