"""Testy pro storage.py."""

from datetime import date
from decimal import Decimal
from pathlib import Path

from budget_app.models import Category, CategoryKind, Expense, Income, InvestmentAccount, Transfer
from budget_app.storage import JsonLedgerRepository, create_default_ledger


DEN = date(2026, 11, 10)


def test_ulozeni_a_nacteni_zachova_vse(tmp_path: Path) -> None:
    # tmp_path = dočasná složka od pytestu, moje data to nepřepíše
    kniha = create_default_ledger()
    pohyby = [
        Income(amount=Decimal("5000"), occurred_on=DEN, account_name="KB",
               category=Category("Brigáda", CategoryKind.INCOME)),
        Expense(amount=Decimal("189.90"), occurred_on=DEN, account_name="Hotovost",
                category=Category("Kebab"), description="U Turka"),
        Transfer(amount=Decimal("2000"), occurred_on=DEN, from_account="KB", to_account="XTB"),
    ]
    for pohyb in pohyby:
        kniha.add_movement(pohyb)

    repo = JsonLedgerRepository(tmp_path / "data.json")
    repo.save(kniha)
    nactena = JsonLedgerRepository(tmp_path / "data.json").load()

    assert nactena.movements == kniha.movements
    assert nactena.categories == kniha.categories
    assert nactena.accounts == kniha.accounts
    assert isinstance(nactena.get_account("XTB"), InvestmentAccount)


def test_soubor_neexistuje(tmp_path: Path) -> None:
    assert not JsonLedgerRepository(tmp_path / "nic.json").exists()


def test_vychozi_data(tmp_path: Path) -> None:
    kniha = create_default_ledger()
    assert kniha.total_balance_on(date(2026, 11, 1)) == Decimal("85150")
    assert len(kniha.categories_of(CategoryKind.INCOME)) == 3