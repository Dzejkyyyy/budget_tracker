"""Testy pohybů peněz."""

from datetime import date
from decimal import Decimal

import pytest

from budget_app.domain.category import Category
from budget_app.domain.movement import Expense, Income, Movement

DEN = date(2026, 9, 1)


def test_prijem_zvysuje_zustatek_sveho_uctu() -> None:
    prijem = Income(
        amount=Decimal("100"),
        occurred_on=DEN,
        account_name="KB",
        category=Category("Brigáda"),
    )
    assert prijem.effect_on("KB") == Decimal("100")
    assert prijem.effect_on("Revolut") == Decimal("0")


def test_vydaj_snizuje_zustatek_sveho_uctu() -> None:
    vydaj = Expense(
        amount=Decimal("250"),
        occurred_on=DEN,
        account_name="KB",
        category=Category("Jídlo"),
    )
    assert vydaj.effect_on("KB") == Decimal("-250")
    assert vydaj.effect_on("Revolut") == Decimal("0")


def test_castka_musi_byt_kladna() -> None:
    with pytest.raises(ValueError):
        Expense(
            amount=Decimal("0"),
            occurred_on=DEN,
            account_name="KB",
            category=Category("Jídlo"),
        )


def test_movement_jde_vytvorit_jen_pres_potomka() -> None:
    with pytest.raises(TypeError):
        Movement(amount=Decimal("1"), occurred_on=DEN)  # type: ignore[abstract]