import operator
import re

import pytest

import cay.main as main
from cay import __version__


class TestTokenize:
    def test_simple(self):
        assert main.tokenize("1 + 2") == ["1", "+", "2"]
        assert main.tokenize("1 + 2 * 3") == ["1", "+", "2", "*", "3"]

    def test_paren(self):
        assert main.tokenize("(1 + 2) * 3") == ["(", "1", "+", "2", ")", "*", "3"]

    def test_2digits(self):
        assert main.tokenize("1 + 2 + 42") == ["1", "+", "2", "+", "42"]


class TestParse:
    def test_simple(self):
        assert main.parse(main.tokenize("1+2")) == [
            main.Token(val=1, type=main.TokenType.integer),
            main.Token(val="+", type=main.TokenType.op),
            main.Token(val=2, type=main.TokenType.integer),
        ]

    def test_paren(self):
        assert main.parse(main.tokenize("(1+2)*3")) == [
            main.Token(val="(", type=main.TokenType.lparen),
            main.Token(val=1, type=main.TokenType.integer),
            main.Token(val="+", type=main.TokenType.op),
            main.Token(val=2, type=main.TokenType.integer),
            main.Token(val=")", type=main.TokenType.rparen),
            main.Token(val="*", type=main.TokenType.op),
            main.Token(val=3, type=main.TokenType.integer),
        ]

    def test_function(self):
        assert main.parse(main.tokenize("fn(1, 2)+42")) == [
            main.Token(val="fn", type=main.TokenType.function),
            main.Token(val="(", type=main.TokenType.lparen),
            main.Token(val=1, type=main.TokenType.integer),
            main.Token(val=2, type=main.TokenType.integer),
            main.Token(val=")", type=main.TokenType.rparen),
            main.Token(val="+", type=main.TokenType.op),
            main.Token(val=42, type=main.TokenType.integer),
        ]


class TestConvert:
    def test_simple(self):
        assert main.convert(main.parse(main.tokenize("3+4"))) == [
            main.Token(val=3, type=main.TokenType.integer),
            main.Token(val=4, type=main.TokenType.integer),
            main.Token(val="+", type=main.TokenType.op),
        ]

    def test_complex(self):
        assert main.convert(main.parse(main.tokenize("3+4*2/(1-5)^2^3"))) == [
            main.Token(val=3, type=main.TokenType.integer),
            main.Token(val=4, type=main.TokenType.integer),
            main.Token(val=2, type=main.TokenType.integer),
            main.Token(val="*", type=main.TokenType.op),
            main.Token(val=1, type=main.TokenType.integer),
            main.Token(val=5, type=main.TokenType.integer),
            main.Token(val="-", type=main.TokenType.op),
            main.Token(val=2, type=main.TokenType.integer),
            main.Token(val=3, type=main.TokenType.integer),
            main.Token(val="^", type=main.TokenType.op),
            main.Token(val="^", type=main.TokenType.op),
            main.Token(val="/", type=main.TokenType.op),
            main.Token(val="+", type=main.TokenType.op),
        ]


class TestEval:
    def test_eval(self):
        assert main.eval(main.parse(main.tokenize("3+4"))) == main.Token(val=7, type=main.TokenType.integer)
        assert main.eval(main.parse(main.tokenize("1+2*3"))) == main.Token(val=7, type=main.TokenType.integer)


def test_main():
    assert 1 == 1
    assert __version__ == "0.1.0"


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("(8 / 2 - 3) * 2", 2.0),
        ("(1+2*3-4) + 5", 8),
        ("10-3-2", 5),
        ("12/3*2", 8.0),
        ("2^3^2", 512),
        ("1.5e-2+.5+2.", 2.515),
        ("7mod4+1", 4),
        ("3+5 mod 3", 2),  # The existing mod precedence matches + and -.
        ("-2^2", -4),
        ("(-2)^2", 4),
        ("2^-3", 0.125),
        ("2^-2^2", 0.0625),
        ("-2^-2", -0.25),
        ("1--2", 3),
        ("2*+--3", 6),
        ("-(2+3)", -5),
        ("-1.2e+1", -12.0),
    ],
)
def test_evaluate(expression, expected):
    result = main.eval(main.read(expression), trace=False)
    expected_type = main.TokenType.float if isinstance(expected, float) else main.TokenType.integer
    assert result.type == expected_type
    if isinstance(expected, float):
        assert result.val == pytest.approx(expected)
    else:
        assert result.val == expected


@pytest.mark.parametrize(
    ("expression", "message"),
    [
        ("(1+2", "Unmatched '('"),
        ("1+2)", "Unmatched ')'"),
        ("()", "Expected an operand before ')'"),
        ("(1+)", "Expected an operand before ')'"),
        ("1+", "Expression ends before an operand"),
        ("1+--", "Expression ends before an operand"),
        ("*2", "Expected an operand before '*'"),
        ("1 2 +", "Missing operator before 2"),
        ("(1)(2)", "Missing operator before '('"),
        ("1 + (2)3", "Missing operator before 3"),
        ("1.2.3", "Missing operator before 0.3"),
        ("1$2", "Unknown token: '$'"),
        ("fn(1, 2)", "Unknown token: 'fn'"),
    ],
)
def test_invalid_expression(expression, message):
    with pytest.raises(ValueError, match=re.escape(message)):
        main.eval(main.read(expression), trace=False)


def test_convert_signed_exponent():
    assert main.convert(main.read("2^-3")) == [
        main.Token(2, main.TokenType.integer),
        main.Token(3, main.TokenType.integer),
        main.Token("-", main.TokenType.unary),
        main.Token("^", main.TokenType.op),
    ]


def test_eval_supports_custom_operators():
    ops = dict(main.global_op)
    ops["+"] = main.Op(operator.sub, 2, main.ConnectivityType.left)
    assert main.eval(main.read("5+2*2"), ops, trace=False) == main.Token(1, main.TokenType.integer)


def test_eval_blank_or_quiet_does_not_print(capsys):
    assert main.eval(main.read("   ")) is None
    assert main.eval(main.read("4"), trace=False) == main.Token(4, main.TokenType.integer)
    assert capsys.readouterr().out == ""


def test_default_eval_keeps_trace(capsys):
    main.eval(main.read("1+2"))
    assert [line.strip() for line in capsys.readouterr().out.splitlines()] == [
        "input>     1 + 2",
        "converted> 1 2 +",
        "processing...",
        "processing... 1",
        "processing... 1 2",
        "processing... 1 2 +",
    ]
