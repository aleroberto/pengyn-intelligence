from pathlib import Path

import pytest

from pengyn_intelligence.reconcile import (
    UnreadableCsvError,
    format_summary,
    parse_money_to_cents,
    reconcile,
)

FIXTURES = Path(__file__).parent / "fixtures"


def _write_csv(path: Path, header: str, rows: list[str]) -> None:
    path.write_text(header + "\n" + "\n".join(rows) + "\n", encoding="utf-8")


def test_perfect_match(tmp_path: Path) -> None:
    sales = tmp_path / "vendas.csv"
    receipts = tmp_path / "recebimentos.csv"
    _write_csv(sales, "external_id,expected_net", ["PED-1,100.00", "PED-2,50.00"])
    _write_csv(receipts, "external_id,amount", ["PED-1,100.00", "PED-2,50.00"])
    summary = reconcile(sales, receipts)
    assert summary.total_sales == 2
    assert summary.total_receipts == 2
    assert summary.matched_sales == 2
    assert summary.divergence_total_cents == 0


def test_unmatched_and_mismatched_values(tmp_path: Path) -> None:
    sales = tmp_path / "vendas.csv"
    receipts = tmp_path / "recebimentos.csv"
    _write_csv(sales, "external_id,expected_net", ["PED-1,80.00", "PED-2,20.00"])
    _write_csv(receipts, "external_id,amount", ["PED-1,70.00", "PED-3,15.50"])
    summary = reconcile(sales, receipts)
    assert summary.amount_mismatches == 1
    assert summary.sales_without_receipt == 1
    assert summary.receipts_without_sale == 1
    assert summary.divergence_total_cents == 4550


def test_duplicate_ids_are_reported_and_last_row_wins(tmp_path: Path) -> None:
    sales = tmp_path / "vendas.csv"
    receipts = tmp_path / "recebimentos.csv"
    _write_csv(sales, "external_id,expected_net", ["PED-1,10.00", "PED-1,20.00"])
    _write_csv(receipts, "external_id,amount", ["PED-1,10.00", "PED-1,20.00"])
    summary = reconcile(sales, receipts)
    assert summary.total_sales == 1
    assert summary.total_receipts == 1
    assert summary.matched_sales == 1
    assert summary.duplicate_sales == 1
    assert summary.duplicate_receipts == 1


def test_blank_ids_are_ignored(tmp_path: Path) -> None:
    sales = tmp_path / "vendas.csv"
    receipts = tmp_path / "recebimentos.csv"
    _write_csv(sales, "external_id,expected_net", [",100.00", " PED-1 ,40.00"])
    _write_csv(receipts, "external_id,amount", [" ,20.00", "PED-1,40.00"])
    summary = reconcile(sales, receipts)
    assert summary.total_sales == summary.total_receipts == 1
    assert summary.matched_sales == 1


def test_header_only_files_are_valid(tmp_path: Path) -> None:
    sales = tmp_path / "vendas.csv"
    receipts = tmp_path / "recebimentos.csv"
    _write_csv(sales, "external_id,expected_net", [])
    _write_csv(receipts, "external_id,amount", [])
    summary = reconcile(sales, receipts)
    assert summary.total_sales == summary.total_receipts == 0
    assert summary.divergence_total_cents == 0


@pytest.mark.parametrize("value", ["", "abc", "NaN", "Infinity", "-Infinity"])
def test_invalid_money_is_rejected(value: str) -> None:
    with pytest.raises(UnreadableCsvError):
        parse_money_to_cents(value)


def test_invalid_amount_reports_file_and_line(tmp_path: Path) -> None:
    sales = tmp_path / "vendas.csv"
    receipts = tmp_path / "recebimentos.csv"
    _write_csv(sales, "external_id,expected_net", ["PED-1,valor-invalido"])
    _write_csv(receipts, "external_id,amount", ["PED-1,10.00"])
    with pytest.raises(UnreadableCsvError, match=r"vendas.csv:2"):
        reconcile(sales, receipts)


def test_combined_fixture_totals() -> None:
    summary = reconcile(FIXTURES / "vendas.csv", FIXTURES / "recebimentos.csv")
    assert summary.total_sales == 4
    assert summary.total_receipts == 4
    assert summary.matched_sales == 2
    assert summary.receipts_without_sale == 1
    assert summary.sales_without_receipt == 1
    assert summary.amount_mismatches == 1
    assert summary.divergence_total_cents == 6000
    assert format_summary(summary).splitlines()[-1] == "Valor total das divergências: 60.00"
