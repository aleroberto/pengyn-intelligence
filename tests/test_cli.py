import subprocess
import sys
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"


def test_cli_reconcile_fixture_output() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pengyn_intelligence",
            "reconcile",
            str(FIXTURES / "vendas.csv"),
            str(FIXTURES / "recebimentos.csv"),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "Vendas conciliadas: 2" in result.stdout
    assert "IDs duplicados em vendas" in result.stdout
    assert result.stdout.endswith("Valor total das divergências: 60.00\n")


def test_cli_invalid_amount_returns_actionable_error(tmp_path: Path) -> None:
    sales = tmp_path / "vendas.csv"
    receipts = tmp_path / "recebimentos.csv"
    sales.write_text("external_id,expected_net\nPED-1,invalid\n", encoding="utf-8")
    receipts.write_text("external_id,amount\nPED-1,10.00\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "pengyn_intelligence", "reconcile", str(sales), str(receipts)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "vendas.csv:2" in result.stderr
