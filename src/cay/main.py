"""Cay: Simple Calculator implementation."""

import enum
import operator as op
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass


class TokenType(enum.Enum):
    """Cay TokenType."""

    integer = enum.auto()
    float = enum.auto()
    op = enum.auto()
    function = enum.auto()
    rparen = enum.auto()
    lparen = enum.auto()
    unary = enum.auto()


class ConnectivityType(enum.Enum):
    right = enum.auto()
    left = enum.auto()


@dataclass
class Token:
    """Cay Token."""

    val: str | int | float
    type: TokenType


@dataclass
class Op:
    cell: Callable
    priority: int
    connectivity: ConnectivityType


global_op = {
    "^": Op(cell=op.pow, priority=4, connectivity=ConnectivityType.right),
    "*": Op(cell=op.mul, priority=3, connectivity=ConnectivityType.left),
    "/": Op(cell=op.truediv, priority=3, connectivity=ConnectivityType.left),
    "+": Op(cell=op.add, priority=2, connectivity=ConnectivityType.left),
    "-": Op(cell=op.sub, priority=2, connectivity=ConnectivityType.left),
    "mod": Op(cell=op.mod, priority=2, connectivity=ConnectivityType.left),
}

_TOKEN = re.compile(r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?|[^\W\d]+|[^\s,]")
_UNARY_OPS = {"+": op.pos, "-": op.neg}
_UNARY_PRIORITY = 3.5  # Lower than power, higher than multiplication.


def print_tokens(exps: list[Token], prefix: str | None = None) -> None:
    if prefix:
        print(prefix, end="")

    for exp in exps:
        value = f"u{exp.val}" if exp.type == TokenType.unary else exp.val
        print(value, end=" ")

    print("")


def tokenize(arg: str) -> list[str]:
    """
    Tokenize.

    >>> tokenize("1+2+42")
    ['1', '+', '2', '+', '42']

    >>> tokenize("(1 + 2) * 3")
    ['(', '1', '+', '2', ')', '*', '3']

    >>> tokenize("1.5e-2*-3")
    ['1.5e-2', '*', '-', '3']
    """
    return _TOKEN.findall(arg)


def parse(exps: list[str]) -> list[Token]:
    """
    Parse.

    >>> parse(tokenize("1+2"))
    [Token(val=1, type=<TokenType.integer: 1>),
     Token(val='+', type=<TokenType.op: 3>),
     Token(val=2, type=<TokenType.integer: 1>)]
    """
    res = []
    for exp in exps:
        match exp:
            case "(":
                token = Token(exp, TokenType.lparen)
            case ")":
                token = Token(exp, TokenType.rparen)
            case "+" | "-" | "*" | "/" | "^" | "mod":
                token = Token(exp, TokenType.op)
            case _:
                try:
                    token = Token(int(exp), TokenType.integer)
                except ValueError:
                    try:
                        token = Token(float(exp), TokenType.float)
                    except ValueError:
                        token = Token(exp, TokenType.function)
        res.append(token)
    return res


def read(arg: str) -> list[Token]:
    return parse(tokenize(arg))


def convert(exps: list[Token], ops: Mapping[str, Op] = global_op) -> list[Token]:
    """Convert infix notation to reverse Polish notation."""
    res: list[Token] = []
    stack: list[Token] = []
    expecting_operand = True
    depth = 0

    for exp in exps:
        match exp.type:
            case TokenType.integer | TokenType.float:
                if not expecting_operand:
                    raise ValueError(f"Missing operator before {exp.val!r}")
                res.append(exp)
                expecting_operand = False
            case TokenType.lparen:
                if not expecting_operand:
                    raise ValueError("Missing operator before '('")
                stack.append(exp)
                depth += 1
            case TokenType.rparen:
                if depth == 0:
                    raise ValueError("Unmatched ')'")
                if expecting_operand:
                    raise ValueError("Expected an operand before ')'")
                while stack[-1].type != TokenType.lparen:
                    res.append(stack.pop())
                stack.pop()
                depth -= 1
            case TokenType.op:
                if expecting_operand:
                    if exp.val not in _UNARY_OPS:
                        raise ValueError(f"Expected an operand before {exp.val!r}")
                    # A prefix sign starts the operand and never pops a pending power operator.
                    stack.append(Token(exp.val, TokenType.unary))
                    continue
                if exp.val not in ops:
                    raise ValueError(f"Unknown operator: {exp.val!r}")
                incoming = ops[exp.val]
                while stack and stack[-1].type != TokenType.lparen:
                    top = stack[-1]
                    priority = _UNARY_PRIORITY if top.type == TokenType.unary else ops[top.val].priority
                    if priority < incoming.priority or (
                        priority == incoming.priority and incoming.connectivity == ConnectivityType.right
                    ):
                        break
                    res.append(stack.pop())
                stack.append(exp)
                expecting_operand = True
            case _:
                raise ValueError(f"Unknown token: {exp.val!r}")

    if depth:
        raise ValueError("Unmatched '('")
    if expecting_operand and (res or stack):
        raise ValueError("Expression ends before an operand")

    res.extend(reversed(stack))
    return res


def eval(exps: list[Token], ops: Mapping[str, Op] = global_op, *, trace: bool = True) -> Token | None:
    """Evaluate infix tokens, optionally omitting the calculation trace."""
    if not exps:
        return None

    converted_exps = convert(exps, ops)

    if trace:
        print_tokens(exps, " input>     ")
        print_tokens(converted_exps, " converted> ")

    stack: list[Token] = []
    for exp in converted_exps:
        if trace:
            print_tokens(stack, " processing... ")
        if exp.type in (TokenType.integer, TokenType.float):
            stack.append(exp)
            continue

        if trace:
            print_tokens(stack + [exp], " processing... ")
        right = stack.pop().val
        if exp.type == TokenType.unary:
            result = _UNARY_OPS[exp.val](right)
        else:
            left = stack.pop().val
            result = ops[exp.val].cell(left, right)

        if isinstance(result, int):
            stack.append(Token(result, TokenType.integer))
        elif isinstance(result, float):
            stack.append(Token(result, TokenType.float))
        else:
            raise ValueError(f"Result is not a real number: {result}")

    return stack[0]


def cay_print(exp: Token | None) -> None:
    if exp:
        print(exp.val)


if __name__ == "__main__":
    import pprint

    while True:
        try:
            exps = read(input("cay> "))
        except EOFError:
            print()
            break
        print(exps)
        pprint.pprint(convert(exps))
        print(eval(exps))
