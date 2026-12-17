"""Testy účtů a výpočtu zůstatku."""

from datetime import date
from decimal import Decimal

import pytest

from budget_app.domain.account import BankAccount, InvestmentAccount
from budget_app.domain.category import Category
from budget_app.domain.movement import Expense, Income
from budget_app.domain.transfer import Transfer

ZACATEK = date(2026, 9, 1)


def kb() -> BankAccount:
    return BankAccount(
        name="KB", opening_date=ZACATEK, opening_balance=Decimal("1000")
    )


def test_zustatek_na_zacatku_je_pocatecni() -> None:
    assert kb().balance_on(ZACATEK, []) == Decimal("1000")


def test_zustatek_zahrnuje_pohyby_do_zvoleneho_dne() -> None:
    pohyby = [
        Income(
            amount=Decimal("200"),
            occurred_on=date(2026, 9, 5),
            account_name="KB",
            category=Category("Brigáda"),
        ),
        Expense(
            amount=Decimal("50"),
            occurred_on=date(2026, 9, 10),
            account_name="KB",
            category=Category("Jídlo"),
        ),
    ]
    assert kb().balance_on(date(2026, 9, 7), pohyby) == Decimal("1200")
    assert kb().balance_on(date(2026, 9, 30), pohyby) == Decimal("1150")


def test_pohyb_pred_zalozenim_uctu_se_ignoruje() -> None:
    stary = Expense(
        amount=Decimal("500"),
        occurred_on=date(2026, 8, 31),
        account_name="KB",
        category=Category("Jídlo"),
    )
    assert kb().balance_on(date(2026, 9, 30), [stary]) == Decimal("1000")


def test_prevod_meni_zustatek_obou_uctu() -> None:
    xtb = InvestmentAccount(name="XTB", opening_date=ZACATEK)
    prevod = Transfer(
        amount=Decimal("300"),
        occurred_on=date(2026, 9, 2),
        from_account="KB",
        to_account="XTB",
    )
    den = date(2026, 9, 30)
    assert kb().balance_on(den, [prevod]) == Decimal("700")
    assert xtb.balance_on(den, [prevod]) == Decimal("300")


def test_investicni_ucet_prijima_jen_prevody() -> None:
    xtb = InvestmentAccount(name="XTB", opening_date=ZACATEK)
    prevod = Transfer(
        amount=Decimal("1"),
        occurred_on=ZACATEK,
        from_account="KB",
        to_account="XTB",
    )
    vydaj = Expense(
        amount=Decimal("1"),
        occurred_on=ZACATEK,
        account_name="XTB",
        category=Category("Jídlo"),
    )
    assert xtb.accepts(prevod)
    assert not xtb.accepts(vydaj)


def test_prazdny_nazev_uctu_je_chyba() -> None:
    with pytest.raises(ValueError):
        BankAccount(name=" ", opening_date=ZACATEK)