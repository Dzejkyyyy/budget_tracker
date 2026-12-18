"""Testy pro převod data a částek ve forms.py."""

from datetime import date
from decimal import Decimal

import pytest

from budget_app.ui.forms import format_date, format_money, parse_amount, parse_date


def test_datum_tam_a_zpet() -> None:
    assert format_date(date(2026, 9, 1)) == "1. 9. 2026"
    assert parse_date("1. 9. 2026") == date(2026, 9, 1)
    assert parse_date("01.09.2026") == date(2026, 9, 1)


def test_spatne_datum_je_chyba() -> None:
    with pytest.raises(ValueError):
        parse_date("2026-09-01")


def test_castka_s_carkou_a_mezerou() -> None:
    assert parse_amount("1 234,50") == Decimal("1234.50")
    assert format_money(Decimal("12345.5")) == "12 345,50 Kč"


@pytest.mark.parametrize("text", ["abc", "0", "-5"])
def test_neplatna_castka_je_chyba(text: str) -> None:
    with pytest.raises(ValueError):
        parse_amount(text)