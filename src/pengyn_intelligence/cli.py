from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pengyn_intelligence.reconcile import UnreadableCsvError, format_summary, reconcile


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pengyn_intelligence")
    subparsers = parser.add_subparsers(dest="command", required=True)
    reconcile_parser = subparsers.add_parser("reconcile", help="Concilia vendas e recebimentos.")
    reconcile_parser.add_argument("vendas", help="Caminho do CSV de vendas.")
    reconcile_parser.add_argument("recebimentos", help="Caminho do CSV de recebimentos.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    sales_path = Path(args.vendas)
    receipts_path = Path(args.recebimentos)

    try:
        summary = reconcile(sales_path, receipts_path)
    except UnreadableCsvError as exc:
        print(f"Erro de entrada: {exc}", file=sys.stderr)
        return 2

    print(format_summary(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
