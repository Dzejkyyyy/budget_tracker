"""Testy pro reports.py."""

from datetime import date
from decimal import Decimal

import pytest

from budget_app.ledger import Ledger
from budget_app.models import (
    BankAccount, Category, CategoryKind, Expense, Income, InvestmentAccount, Month, Transfer,
)
from budget_app.reports import ReportService


LISTOPAD = Month(2026, 11)
PROSINEC = Month(2026, 12)
JIDLO = Category("Jídlo", CategoryKind.EXPENSE)
KEBAB = Category("Kebab", CategoryKind.EXPENSE)
BRIGADA = Category("Brigáda", CategoryKind.INCOME)


@pytest.fixture
def report() -> ReportService:
    kniha = Ledger()
    kniha.add_account(BankAccount(name="KB", opening_date=date(2026, 11, 1), opening_balance=Decimal("10000")))
    kniha.add_account(InvestmentAccount(name="XTB", opening_date=date(2026, 11, 1)))
    for kategorie in (JIDLO, KEBAB, BRIGADA):
        kniha.add_category(kategorie)
    pohyby = [
        Income(amount=Decimal("5000"), occurred_on=date(2026, 11, 5), account_name="KB", category=BRIGADA),
        Expense(amount=Decimal("300"), occurred_on=date(2026, 11, 6), account_name="KB", category=JIDLO),
        Expense(amount=Decimal("1200"), occurred_on=date(2026, 11, 7), account_name="KB", category=KEBAB),
        Transfer(amount=Decimal("2000"), occurred_on=date(2026, 11, 8), from_account="KB", to_account="XTB"),
        Expense(amount=Decimal("4000"), occurred_on=date(2026, 12, 2), account_name="KB", category=JIDLO),
    ]
    for pohyb in pohyby:
        kniha.add_movement(pohyb)
    return ReportService(kniha)


def test_mesicni_souhrn(report: ReportService) -> None:
    souhrn = report.monthly_summary(LISTOPAD)
    assert souhrn.income == Decimal("5000")
    assert souhrn.expense == Decimal("1500")
    assert souhrn.profit == Decimal("3500")
    assert souhrn.invested == Decimal("2000")


def test_zustatky_na_konci_mesice(report: ReportService) -> None:
    assert report.month_end_balances(LISTOPAD) == {"KB": Decimal("11500"), "XTB": Decimal("2000")}


def test_svicky_navazuji(report: ReportService) -> None:
    listopad, prosinec = report.profit_candles([LISTOPAD, PROSINEC])
    assert (listopad.open, listopad.close) == (Decimal("0"), Decimal("3500"))
    assert (prosinec.open, prosinec.close) == (Decimal("3500"), Decimal("-500"))
    assert listopad.is_rising and not prosinec.is_rising


def test_rozpad_vydaju_od_nejvetsiho(report: ReportService) -> None:
    assert report.category_breakdown(LISTOPAD, CategoryKind.EXPENSE) == [
        (KEBAB, Decimal("1200")),
        (JIDLO, Decimal("300")),
    ]


def test_seznam_mesicu(report: ReportService) -> None:
    assert report.months(date(2027, 1, 10)) == [LISTOPAD, PROSINEC, Month(2027, 1)]


def test_rocni_souhrn(report: ReportService) -> None:
    rok = report.yearly_summary(2026)
    assert rok.label == "Rok 2026"
    assert rok.profit == Decimal("-500")