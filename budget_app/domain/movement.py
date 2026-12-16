"""Pohyby peněz: příjem a výdaj (vrstva domain)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from budget_app.domain.category import Category


@dataclass(frozen=True, kw_only=True)
class Movement(ABC):
    """Společný základ všech pohybů peněz.

    Abstr a polym. Každý druh pohybu sám určuje,
    jak ovlivní zůstatek účtu. Částka je vždy kladná, o směru
    rozhoduje typ třídy.
    """

    amount: Decimal
    occurred_on: date
    description: str = ""

    def __post_init__(self) -> None:
        """Ochrana platnosti dat: částka musí být kladná."""
        if self.amount <= 0:
            raise ValueError("Částka musí být kladná.")

    @abstractmethod
    def effect_on(self, account_name: str) -> Decimal:
        """Vrátí změnu zůstatku zadaného účtu způsobenou tímto pohybem."""


@dataclass(frozen=True, kw_only=True)
class Income(Movement):
    """Příjem: zvyšuje zůstatek jednoho účtu."""

    account_name: str
    category: Category

    def effect_on(self, account_name: str) -> Decimal:
        if account_name == self.account_name:
            return self.amount
        return Decimal(0)


@dataclass(frozen=True, kw_only=True)
class Expense(Movement):
    """Výdaj: snižuje zůstatek jednoho účtu."""

    account_name: str
    category: Category

    def effect_on(self, account_name: str) -> Decimal:
        if account_name == self.account_name:
            return -self.amount
        return Decimal(0)