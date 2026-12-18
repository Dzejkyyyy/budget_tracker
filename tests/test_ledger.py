"""Testy pro ledger.py."""

from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from budget_app.ledger import Ledger
from budget_app.models import (
    BankAccount, Category, CategoryKind, Expense, InvestmentAccount, Transfer,
)


ZACATEK = date(2026, 9, 1)
KONEC = date(2026, 9, 30)
JIDLO = Category("Jídlo", CategoryKind.EXPENSE)
BRIGADA = Category("Brigáda", CategoryKind.INCOME)


def vydaj(ucet: str, castka: str, den: date = ZACATEK, kategorie: Category = JIDLO) -> Expense:
    return Expense(amount=Decimal(castka), occurred_on=den, account_name=ucet, category=kategorie)


@pytest.fixture
def ledger() -> Ledger:
    kniha = Ledger()
    kniha.add_account(BankAccount(name="KB", opening_date=ZACATEK, opening_balance=Decimal("1000")))
    kniha.add_account(InvestmentAccount(name="XTB", opening_date=ZACATEK))
    kniha.add_category(JIDLO)
    kniha.add_category(BRIGADA)
    return kniha


def test_duplicitni_ucet_je_chyba(ledger: Ledger) -> None:
    with pytest.raises(ValueError):
        ledger.add_account(BankAccount(name="KB", opening_date=ZACATEK))


def test_pohyb_na_neexistujicim_uctu_je_chyba(ledger: Ledger) -> None:
    with pytest.raises(ValueError):
        ledger.add_movement(vydaj("Neexistuje", "10"))


def test_neznama_kategorie_je_chyba(ledger: Ledger) -> None:
    with pytest.raises(ValueError):
        ledger.add_movement(vydaj("KB", "10", kategorie=Category("Neznámá")))


def test_vydaj_s_kategorii_prijmu_je_chyba(ledger: Ledger) -> None:
    with pytest.raises(ValueError):
        ledger.add_movement(vydaj("KB", "10", kategorie=BRIGADA))


def test_investicni_ucet_odmitne_vydaj(ledger: Ledger) -> None:
    with pytest.raises(ValueError):
        ledger.add_movement(vydaj("XTB", "10"))


def test_prevod_nemeni_celkovy_zustatek(ledger: Ledger) -> None:
    ledger.add_movement(
        Transfer(amount=Decimal("300"), occurred_on=date(2026, 9, 2), from_account="KB", to_account="XTB")
    )
    assert ledger.balance_on("KB", KONEC) == Decimal("700")
    assert ledger.balance_on("XTB", KONEC) == Decimal("300")
    assert ledger.total_balance_on(KONEC) == Decimal("1000")


def test_uprava_pohybu_zachova_id(ledger: Ledger) -> None:
    puvodni = vydaj("KB", "100")
    ledger.add_movement(puvodni)
    ledger.update_movement(replace(puvodni, amount=Decimal("40")))
    assert ledger.get_movement(puvodni.id).amount == Decimal("40")
    assert len(ledger.movements) == 1


def test_neplatna_uprava_nic_nezmeni(ledger: Ledger) -> None:
    puvodni = vydaj("KB", "100")
    ledger.add_movement(puvodni)
    with pytest.raises(ValueError):
        ledger.update_movement(replace(puvodni, account_name="XTB"))
    assert ledger.get_movement(puvodni.id) == puvodni


def test_smazani_pohybu(ledger: Ledger) -> None:
    pohyb = vydaj("KB", "100")
    ledger.add_movement(pohyb)
    ledger.remove_movement(pohyb.id)
    assert ledger.movements == ()


def test_pouzitou_kategorii_nejde_smazat(ledger: Ledger) -> None:
    ledger.add_movement(vydaj("KB", "100"))
    with pytest.raises(ValueError):
        ledger.remove_category(JIDLO)


def test_kategorie_podle_druhu(ledger: Ledger) -> None:
    assert ledger.categories_of(CategoryKind.INCOME) == (BRIGADA,)



def test_uprava_pocatecniho_zustatku(ledger: Ledger) -> None:
    kb = ledger.get_account("KB")
    ledger.update_account(replace(kb, opening_balance=Decimal("2000")))
    assert ledger.balance_on("KB", KONEC) == Decimal("2000")
    assert isinstance(ledger.get_account("KB"), BankAccount)


def test_uprava_neexistujiciho_uctu_je_chyba(ledger: Ledger) -> None:
    with pytest.raises(ValueError):
        ledger.update_account(BankAccount(name="Neexistuje", opening_date=ZACATEK))