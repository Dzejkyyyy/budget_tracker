"""Výpočty pro tabulky a grafy (nic nemění, jen počítá z Ledgeru)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from budget_app.ledger import Ledger
from budget_app.models import (
    Category, CategoryKind, Expense, Income, InvestmentAccount, Month, Transfer, months_between,
)


@dataclass(frozen=True)
class Summary:
    """Jeden řádek tabulky zisk/ztráta (za měsíc nebo za rok)."""

    label: str
    income: Decimal
    expense: Decimal
    invested: Decimal

    @property
    def profit(self) -> Decimal:
        # kladné = zisk, záporné = ztráta (převody se nepočítají)
        return self.income - self.expense


@dataclass(frozen=True)
class Candle:
    """Jedna svíčka v grafu: kumulovaný zisk na začátku (open) a na konci (close) měsíce."""

    month: Month
    open: Decimal
    close: Decimal

    @property
    def is_rising(self) -> bool:
        return self.close >= self.open


class ReportService:
    """Počítá čísla pro tabulky a grafy.

    Ledger dostane v konstruktoru, sama si ho nevytváří (DIP). V testech
    jí tak můžu dát vlastní testovací data.
    """

    def __init__(self, ledger: Ledger) -> None:
        self._ledger = ledger

    def months(self, today: date) -> list[Month]:
        """Měsíce od založení prvního účtu do dneška."""
        if not self._ledger.accounts:
            return [Month.of(today)]
        first = min(account.opening_date for account in self._ledger.accounts)
        return months_between(Month.of(first), Month.of(today))

    def monthly_summary(self, month: Month) -> Summary:
        """Příjmy, výdaje a kolik šlo na investiční účty za měsíc."""
        return self._summarize(str(month), month.contains)

    def yearly_summary(self, year: int) -> Summary:
        """To samé za celý rok."""
        return self._summarize(f"Rok {year}", lambda day: day.year == year)

    def month_end_balances(self, month: Month) -> dict[str, Decimal]:
        """Zůstatek každého účtu k poslednímu dni měsíce."""
        return {
            account.name: self._ledger.balance_on(account.name, month.last_day)
            for account in self._ledger.accounts
        }

    def profit_candles(self, months: list[Month]) -> list[Candle]:
        """Svíčky pro graf. Close jednoho měsíce je open dalšího."""
        candles: list[Candle] = []
        running = Decimal(0)
        for month in months:
            close = running + self.monthly_summary(month).profit
            candles.append(Candle(month, running, close))
            running = close
        return candles

    def category_breakdown(self, month: Month, kind: CategoryKind) -> list[tuple[Category, Decimal]]:
        """Součty podle kategorií (příjmů nebo výdajů), od největší."""
        wanted = Income if kind is CategoryKind.INCOME else Expense
        totals: dict[Category, Decimal] = {}
        for movement in self._ledger.movements:
            if isinstance(movement, wanted) and month.contains(movement.occurred_on):
                totals[movement.category] = totals.get(movement.category, Decimal(0)) + movement.amount
        return sorted(totals.items(), key=lambda item: item[1], reverse=True)

    def _summarize(self, label: str, in_period: Callable[[date], bool]) -> Summary:
        # in_period je funkce, která řekne, jestli datum patří do období
        income = expense = invested = Decimal(0)
        for movement in self._ledger.movements:
            if not in_period(movement.occurred_on):
                continue
            if isinstance(movement, Income):
                income += movement.amount
            elif isinstance(movement, Expense):
                expense += movement.amount
            elif isinstance(movement, Transfer) and self._is_investment_deposit(movement):
                invested += movement.amount
        return Summary(label, income, expense, invested)

    def _is_investment_deposit(self, transfer: Transfer) -> bool:
        # vklad = převod z běžného účtu na investiční
        target = self._ledger.get_account(transfer.to_account)
        source = self._ledger.get_account(transfer.from_account)
        return isinstance(target, InvestmentAccount) and not isinstance(source, InvestmentAccount)