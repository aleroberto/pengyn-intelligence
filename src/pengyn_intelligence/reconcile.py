from __future__ import annotations

import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path


class UnreadableCsvError(Exception):
    """Raised when an input CSV cannot be interpreted safely."""


@dataclass(frozen=True)
class Summary:
    total_sales: int
    total_receipts: int
    matched_sales: int
    receipts_without_sale: int
    sales_without_receipt: int
    amount_mismatches: int
    divergence_total_cents: int
    duplicate_sales: int = 0
    duplicate_receipts: int = 0


def parse_money_to_cents(value: str) -> int:
    try:
        amount = Decimal(value.strip())
        if not amount.is_finite():
            raise InvalidOperation
        cents = (amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return int(cents)
    except (InvalidOperation, AttributeError, ValueError) as exc:
        raise UnreadableCsvError(f"valor monetário inválido: {value!r}") from exc


def format_reais(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    absolute = abs(cents)
    return f"{sign}{absolute // 100}.{absolute % 100:02d}"


def format_summary(summary: Summary) -> str:
    return "\n".join([
        f"Total de vendas: {summary.total_sales}",
        f"Total de recebimentos: {summary.total_receipts}",
        f"Vendas conciliadas: {summary.matched_sales}",
        f"Recebimentos sem venda: {summary.receipts_without_sale}",
        f"Vendas sem recebimento: {summary.sales_without_receipt}",
        f"Divergências de valor: {summary.amount_mismatches}",
        f"IDs duplicados em vendas (última ocorrência considerada): {summary.duplicate_sales}",
        f"IDs duplicados em recebimentos (última ocorrência considerada): {summary.duplicate_receipts}",
        f"Valor total das divergências: {format_reais(summary.divergence_total_cents)}",
    ])


def _load_amount_by_id(path: Path, amount_column: str) -> tuple[dict[str, int], int]:
    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None:
                raise UnreadableCsvError(f"CSV sem cabeçalho: {path}")
            if "external_id" not in reader.fieldnames:
                raise UnreadableCsvError(f"coluna external_id ausente: {path}")
            if amount_column not in reader.fieldnames:
                raise UnreadableCsvError(f"coluna {amount_column} ausente: {path}")

            records: dict[str, int] = {}
            duplicates = 0
            for line_number, row in enumerate(reader, start=2):
                external_id = (row.get("external_id") or "").strip()
                if not external_id:
                    continue
                raw_amount = row.get(amount_column) or ""
                try:
                    amount = parse_money_to_cents(raw_amount)
                except UnreadableCsvError as exc:
                    raise UnreadableCsvError(
                        f"{path}:{line_number}: {amount_column} inválido para {external_id!r}: {raw_amount!r}"
                    ) from exc
                if external_id in records:
                    duplicates += 1
                records[external_id] = amount
            return records, duplicates
    except OSError as exc:
        raise UnreadableCsvError(f"não foi possível ler {path}: {exc}") from exc


def reconcile(sales_path: str | Path, receipts_path: str | Path) -> Summary:
    sales, duplicate_sales = _load_amount_by_id(Path(sales_path), "expected_net")
    receipts, duplicate_receipts = _load_amount_by_id(Path(receipts_path), "amount")

    sale_ids = set(sales)
    receipt_ids = set(receipts)
    common_ids = sale_ids & receipt_ids

    matched = 0
    mismatches = 0
    divergence = 0
    for external_id in common_ids:
        expected = sales[external_id]
        received = receipts[external_id]
        if expected == received:
            matched += 1
        else:
            mismatches += 1
            divergence += abs(expected - received)

    only_sales = sale_ids - receipt_ids
    only_receipts = receipt_ids - sale_ids
    divergence += sum(sales[external_id] for external_id in only_sales)
    divergence += sum(receipts[external_id] for external_id in only_receipts)

    return Summary(
        total_sales=len(sales),
        total_receipts=len(receipts),
        matched_sales=matched,
        receipts_without_sale=len(only_receipts),
        sales_without_receipt=len(only_sales),
        amount_mismatches=mismatches,
        divergence_total_cents=divergence,
        duplicate_sales=duplicate_sales,
        duplicate_receipts=duplicate_receipts,
    )
