"""Základní třídy aplikace: kategorie, měsíc, pohyby peněz a účty.

Nic tady neví o okně ani o ukládání do souboru.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from calendar import monthrange
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import ClassVar
from uuid import uuid4


# ===== Kategorie ===================================================


class CategoryKind(Enum):
    """Jestli je kategorie pro příjmy, nebo pro výdaje."""

    INCOME = "příjem"
    EXPENSE = "výdaj"


@dataclass(frozen=True)
class Category:
    """Kategorie, např. Jídlo nebo Brigáda.

    frozen = po vytvoření se nedá změnit. Dvě kategorie se stejným
    názvem a druhem jsou si rovny.
    """

    name: str
    kind: CategoryKind = CategoryKind.EXPENSE

    def __post_init__(self) -> None:
        # prázdný název nedává smysl
        if not self.name.strip():
            raise ValueError("Název kategorie nesmí být prázdný.")


# ===== Kalendářní měsíc ============================================


@dataclass(frozen=True, order=True)
class Month:
    """Jeden měsíc, např. 11/2026.

    Aplikace pracuje po měsících, tak mám počítání prvního/posledního
    dne a dalšího měsíce na jednom místě. order=True -> měsíce jdou
    porovnávat (listopad < prosinec).
    """

    year: int
    month: int

    def __post_init__(self) -> None:
        # měsíc 13 neexistuje
        if not 1 <= self.month <= 12:
            raise ValueError("Měsíc musí být v rozsahu 1 až 12.")

    @classmethod
    def of(cls, day: date) -> Month:
        """Měsíc, do kterého patří daný den."""
        return cls(day.year, day.month)

    @property
    def first_day(self) -> date:
        return date(self.year, self.month, 1)

    @property
    def last_day(self) -> date:
        return date(self.year, self.month, monthrange(self.year, self.month)[1])

    def next(self) -> Month:
        # po prosinci je leden dalšího roku
        if self.month == 12:
            return Month(self.year + 1, 1)
        return Month(self.year, self.month + 1)

    def contains(self, day: date) -> bool:
        return self.first_day <= day <= self.last_day

    def __str__(self) -> str:
        # takhle se měsíc vypíše v aplikaci
        return f"{self.month}/{self.year}"


def months_between(start: Month, end: Month) -> list[Month]:
    """Seznam měsíců od start do end (včetně obou)."""
    result: list[Month] = []
    current = start
    while current <= end:
        result.append(current)
        current = current.next()
    return result


# ===== Pohyby peněz (příjem, výdaj, převod) ========================


def _new_id() -> str:
    # náhodné id, abych poznal pohyb i při úpravě a mazání
    return uuid4().hex


@dataclass(frozen=True, kw_only=True)
class Movement(ABC):
    """Společný předek příjmu, výdaje a převodu (abstraktní třída).

    Částka je vždy kladná. Jestli peníze přibydou nebo ubydou, určí
    každý potomek sám v effect_on() -> polymorfismus.
    """

    amount: Decimal
    occurred_on: date
    description: str = ""
    id: str = field(default_factory=_new_id)

    def __post_init__(self) -> None:
        # záporné částky nepovoluju, směr dává typ pohybu
        if self.amount <= 0:
            raise ValueError("Částka musí být kladná.")

    @abstractmethod
    def effect_on(self, account_name: str) -> Decimal:
        """O kolik tento pohyb změní zůstatek daného účtu."""

    @abstractmethod
    def account_names(self) -> tuple[str, ...]:
        """Kterých účtů se pohyb týká."""


@dataclass(frozen=True, kw_only=True)
class Income(Movement):
    """Příjem - peníze přibydou na jeden účet."""

    account_name: str
    category: Category

    def effect_on(self, account_name: str) -> Decimal:
        if account_name == self.account_name:
            return self.amount
        return Decimal(0)

    def account_names(self) -> tuple[str, ...]:
        return (self.account_name,)


@dataclass(frozen=True, kw_only=True)
class Expense(Movement):
    """Výdaj - peníze ubydou z jednoho účtu."""

    account_name: str
    category: Category

    def effect_on(self, account_name: str) -> Decimal:
        if account_name == self.account_name:
            return -self.amount
        return Decimal(0)

    def account_names(self) -> tuple[str, ...]:
        return (self.account_name,)


@dataclass(frozen=True, kw_only=True)
class Transfer(Movement):
    """Převod mezi mými účty (např. KB -> XTB).

    Není to příjem ani výdaj, takže nemá kategorii a nepočítá se
    do výdajů. Jednomu účtu ubere, druhému přidá.
    """

    from_account: str
    to_account: str

    def __post_init__(self) -> None:
        super().__post_init__()  # kontrola částky z Movement
        # převod na stejný účet nedává smysl
        if self.from_account == self.to_account:
            raise ValueError("Zdrojový a cílový účet se musí lišit.")

    def effect_on(self, account_name: str) -> Decimal:
        if account_name == self.from_account:
            return -self.amount
        if account_name == self.to_account:
            return self.amount
        return Decimal(0)

    def account_names(self) -> tuple[str, ...]:
        return (self.from_account, self.to_account)


# ===== Účty ========================================================


@dataclass(frozen=True, kw_only=True)
class Account:
    """Účet s počátečním zůstatkem k nějakému dni.

    Aktuální zůstatek si nikde neukládám, vždycky ho spočítám
    z počátečního zůstatku a pohybů. Díky tomu nemůže nesedět.
    """

    kind: ClassVar[str] = "Účet"

    name: str
    opening_date: date
    opening_balance: Decimal = Decimal(0)

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Název účtu nesmí být prázdný.")

    def accepts(self, movement: Movement) -> bool:
        """Jestli tenhle účet takový pohyb povolí (běžný účet povolí vše)."""
        return True

    def balance_on(self, day: date, movements: Iterable[Movement]) -> Decimal:
        """Zůstatek na konci daného dne.

        Beru jen pohyby od založení účtu do toho dne.
        """
        changes = (
            movement.effect_on(self.name)
            for movement in movements
            if self.opening_date <= movement.occurred_on <= day
        )
        return self.opening_balance + sum(changes, Decimal(0))


@dataclass(frozen=True, kw_only=True)
class CashAccount(Account):
    """Hotovost."""

    kind: ClassVar[str] = "Hotovost"


@dataclass(frozen=True, kw_only=True)
class BankAccount(Account):
    """Běžný bankovní účet nebo karta (KB, Revolut, ISIC)."""

    kind: ClassVar[str] = "Bankovní účet"


@dataclass(frozen=True, kw_only=True)
class InvestmentAccount(Account):
    """Investiční účet (XTB, Revolut Crypto).

    Sleduju jen vklady a výběry, ne hodnotu investic, takže
    přepisuju accepts() a povolím jen převody.
    """

    kind: ClassVar[str] = "Investiční účet"

    def accepts(self, movement: Movement) -> bool:
        return isinstance(movement, Transfer)