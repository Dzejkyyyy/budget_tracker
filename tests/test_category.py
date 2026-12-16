"""Testy třídy Category."""

import pytest

from budget_app.domain.category import Category


def test_kategorie_uchova_nazev() -> None:
    assert Category("Jídlo").name == "Jídlo"


def test_prazdny_nazev_je_chyba() -> None:
    with pytest.raises(ValueError):
        Category("   ")