"""Převod peněz mezi dvěma účty (vrstva domain)."""

from dataclasses import dataclass
from decimal import Decimal

from budget_app.domain.movement import Movement


@dataclass(frozen=True, kw_only=True)
class Transfer(Movement):
    """Převod: ubere peníze zdrojovému účtu a přidá je cílovému.

    Polym. Není to příjem ani výdaj, proto nemá
    kategorii a nezkresluje přehled výdajů.
    """

    from_account: str
    to_account: str

    def __post_init__(self) -> None:
        """Ochrana platnosti dat: účty se musí lišit."""
        super().__post_init__()
        if self.from_account == self.to_account:
            raise ValueError("Zdrojový a cílový účet se musí lišit.")

    def effect_on(self, account_name: str) -> Decimal:
        if account_name == self.from_account:
            return -self.amount
        if account_name == self.to_account:
            return self.amount
        return Decimal(0)