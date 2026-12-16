import subprocess
import sys

import pytest

from cay.cli import cli


def run_cli(*args, stdin=""):
    return subprocess.run(
        [sys.executable, "-m", "cay.cli", *args],
        input=stdin,
        capture_output=True,
        text=True,
        timeout=5,
    )


@pytest.mark.parametrize(
    ("argv", "output"),
    [
        (["(2+3)*4"], "20\n"),
        (["--", "-2^2"], "-4\n"),
        (["2^-3"], "0.125\n"),
    ],
)
def test_one_shot(argv, output):
    result = run_cli(*argv)
    assert result.returncode == 0
    assert result.stdout == output
    assert result.stderr == ""


@pytest.mark.parametrize(
    ("expression", "message"),
    [
        ("1/0", "cay: division by zero\n"),
        ("1+", "cay: Expression ends before an operand\n"),
        (" ", "cay: Expected an expression\n"),
    ],
)
def test_one_shot_errors_use_stderr(expression, message):
    result = run_cli(expression)
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == message


def test_repl_recovers_and_exits_at_end_of_input():
    result = run_cli(stdin="\n1+\n1/0\n(2+3)*4\n")
    assert result.returncode == 0
    assert result.stderr == ""
    assert "Expression ends before an operand" in result.stdout
    assert "division by zero" in result.stdout
    assert "converted> 2 3 + 4 *" in result.stdout
    assert "\n20\n" in result.stdout
    assert result.stdout.count("cay> ") == 5


def test_repl_keyboard_interrupt(monkeypatch, capsys):
    def interrupt(_prompt):
        raise KeyboardInterrupt

    monkeypatch.setattr("builtins.input", interrupt)
    assert cli([]) == 130
    assert capsys.readouterr().out == "\n"
