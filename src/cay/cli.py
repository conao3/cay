"""Command-line interface for Cay."""

import argparse
import sys
from collections.abc import Sequence

from . import main


def _repl() -> int:
    while True:
        try:
            main.cay_print(main.eval(main.read(input("cay> "))))
        except EOFError:
            print()
            return 0
        except KeyboardInterrupt:
            print()
            return 130
        except (ValueError, ArithmeticError) as exc:
            print(exc)


def cli(argv: Sequence[str] | None = None) -> int:
    """Evaluate one expression, or start the REPL when no expression is given."""
    parser = argparse.ArgumentParser(
        description="Evaluate an arithmetic expression or start an interactive calculator."
    )
    parser.add_argument("expression", nargs="?", help="quoted expression (use -- before a leading minus sign)")
    args = parser.parse_args(argv)
    if args.expression is None:
        return _repl()

    try:
        result = main.eval(main.read(args.expression), trace=False)
        if result is None:
            raise ValueError("Expected an expression")
    except (ValueError, ArithmeticError) as exc:
        print(f"cay: {exc}", file=sys.stderr)
        return 1
    main.cay_print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
