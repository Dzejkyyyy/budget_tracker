"""Testy pro models.py."""

from datetime import date
from decimal import Decimal

import pytest

from budget_app.models import (
    BankAccount, Category, CategoryKind, Expense, Income, InvestmentAccount, Month,
    Movement, Transfer, months_between,
)

DEN = date(2026, 9, 1)
ZACATEK = DEN


# ----- Category -------------------------------------------------------


def test_stejny_nazev_a_druh_je_stejna_kategorie() -> None:
    assert Category("Jídlo") == Category("Jídlo", CategoryKind.EXPENSE)


def test_vychozi_druh_je_vydaj() -> None:
    assert Category("Jídlo").kind is CategoryKind.EXPENSE


def test_prijem_a_vydaj_se_stejnym_nazvem_se_lisi() -> None:
    assert Category("Ostatní", CategoryKind.INCOME) != Category("Ostatní")


def test_prazdny_nazev_je_chyba() -> None:
    with pytest.raises(ValueError):
        Category("  ")


# ----- Month ---------------------------------------------------------


def test_hranice_mesice() -> None:
    unor = Month(2028, 2)  # přestupný rok
    assert unor.first_day == date(2028, 2, 1)
    assert unor.last_day == date(2028, 2, 29)


def test_po_prosinci_je_leden() -> None:
    assert Month(2026, 12).next() == Month(2027, 1)


def test_mesic_ze_dne_a_obsahuje() -> None:
    listopad = Month.of(date(2026, 11, 15))
    assert listopad == Month(2026, 11)
    assert listopad.contains(date(2026, 11, 30))
    assert not listopad.contains(date(2026, 12, 1))


def test_vycet_mesicu_pres_novy_rok() -> None:
    assert months_between(Month(2026, 11), Month(2027, 1)) == [
        Month(2026, 11),
        Month(2026, 12),
        Month(2027, 1),
    ]


def test_neplatny_mesic_je_chyba() -> None:
    with pytest.raises(ValueError):
        Month(2026, 13)


# ----- Income a Expense ----------------------------------------------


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


# ----- Transfer ------------------------------------------------------


def test_prevod_ubere_zdroji_a_prida_cili() -> None:
    prevod = Transfer(amount=Decimal("500"), occurred_on=DEN, from_account="KB", to_account="XTB")
    assert prevod.effect_on("KB") == Decimal("-500")
    assert prevod.effect_on("XTB") == Decimal("500")
    assert prevod.effect_on("Revolut") == Decimal("0")


def test_prevod_na_stejny_ucet_je_chyba() -> None:
    with pytest.raises(ValueError):
        Transfer(amount=Decimal("500"), occurred_on=DEN, from_account="KB", to_account="KB")


def test_prevod_musi_mit_kladnou_castku() -> None:
    with pytest.raises(ValueError):
        Transfer(amount=Decimal("-5"), occurred_on=DEN, from_account="KB", to_account="XTB")


# ----- Account -------------------------------------------------------


def kb() -> BankAccount:
    return BankAccount(name="KB", opening_date=ZACATEK, opening_balance=Decimal("1000"))


def test_zustatek_na_zacatku_je_pocatecni() -> None:
    assert kb().balance_on(ZACATEK, []) == Decimal("1000")


def test_zustatek_zahrnuje_pohyby_do_zvoleneho_dne() -> None:
    pohyby = [
        Income(amount=Decimal("200"), occurred_on=date(2026, 9, 5), account_name="KB", category=Category("Brigáda")),
        Expense(amount=Decimal("50"), occurred_on=date(2026, 9, 10), account_name="KB", category=Category("Jídlo")),
    ]
    assert kb().balance_on(date(2026, 9, 7), pohyby) == Decimal("1200")
    assert kb().balance_on(date(2026, 9, 30), pohyby) == Decimal("1150")


def test_pohyb_pred_zalozenim_uctu_se_ignoruje() -> None:
    stary = Expense(amount=Decimal("500"), occurred_on=date(2026, 8, 31), account_name="KB", category=Category("Jídlo"))
    assert kb().balance_on(date(2026, 9, 30), [stary]) == Decimal("1000")


def test_prevod_meni_zustatek_obou_uctu() -> None:
    xtb = InvestmentAccount(name="XTB", opening_date=ZACATEK)
    prevod = Transfer(amount=Decimal("300"), occurred_on=date(2026, 9, 2), from_account="KB", to_account="XTB")
    den = date(2026, 9, 30)
    assert kb().balance_on(den, [prevod]) == Decimal("700")
    assert xtb.balance_on(den, [prevod]) == Decimal("300")


def test_investicni_ucet_prijima_jen_prevody() -> None:
    xtb = InvestmentAccount(name="XTB", opening_date=ZACATEK)
    prevod = Transfer(amount=Decimal("1"), occurred_on=ZACATEK, from_account="KB", to_account="XTB")
    vydaj = Expense(amount=Decimal("1"), occurred_on=ZACATEK, account_name="XTB", category=Category("Jídlo"))
    assert xtb.accepts(prevod)
    assert not xtb.accepts(vydaj)


def test_prazdny_nazev_uctu_je_chyba() -> None:
    with pytest.raises(ValueError):
        BankAccount(name=" ", opening_date=ZACATEK)