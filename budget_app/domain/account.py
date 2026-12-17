"""Účty se zůstatkem (vrstva domain)."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import ClassVar

from budget_app.domain.movement import Movement
from budget_app.domain.transfer import Transfer


@dataclass(frozen=True, kw_only=True)
class Account:
    """Účet s počátečním zůstatkem k určitému dni.

    zapouz. Aktuální zůstatek se nikde neukládá, vždy se
    vypočítá z počátečního zůstatku a pohybů, takže si nemůže odporovat.
    """

    kind: ClassVar[str] = "Účet"

    name: str
    opening_date: date
    opening_balance: Decimal = Decimal(0)

    def __post_init__(self) -> None:
        """Ochrana platnosti dat: název nesmí být prázdný."""
        if not self.name.strip():
            raise ValueError("Název účtu nesmí být prázdný.")

    def accepts(self, movement: Movement) -> bool:
        """Říká, zda tento druh účtu smí takový pohyb přijmout."""
        return True

    def balance_on(self, day: date, movements: Iterable[Movement]) -> Decimal:
        """Vrátí zůstatek na konci zadaného dne.

        Počítají se jen pohyby od data založení účtu do zadaného dne.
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

    Polym. přijímá jen převody (vklady a výběry), protože
    tržní hodnotu investic nesledujeme.
    """

    kind: ClassVar[str] = "Investiční účet"

    def accepts(self, movement: Movement) -> bool:
        return isinstance(movement, Transfer)