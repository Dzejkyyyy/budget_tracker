"""Testy převodu mezi účty."""

from datetime import date
from decimal import Decimal

import pytest

from budget_app.domain.transfer import Transfer

DEN = date(2026, 9, 1)


def test_prevod_ubere_zdroji_a_prida_cili() -> None:
    prevod = Transfer(
        amount=Decimal("500"),
        occurred_on=DEN,
        from_account="KB",
        to_account="XTB",
    )
    assert prevod.effect_on("KB") == Decimal("-500")
    assert prevod.effect_on("XTB") == Decimal("500")
    assert prevod.effect_on("Revolut") == Decimal("0")


def test_prevod_na_stejny_ucet_je_chyba() -> None:
    with pytest.raises(ValueError):
        Transfer(
            amount=Decimal("500"),
            occurred_on=DEN,
            from_account="KB",
            to_account="KB",
        )


def test_prevod_musi_mit_kladnou_castku() -> None:
    with pytest.raises(ValueError):
        Transfer(
            amount=Decimal("-5"),
            occurred_on=DEN,
            from_account="KB",
            to_account="XTB",
        )