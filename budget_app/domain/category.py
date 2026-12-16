"""Kategorie transakcí (vrstva domain)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Category:
    """Pojmenovaná skupina transakcí, např. "Jídlo" nebo "Brigáda".

    Neměnný objekt (frozen). Po vytvoření nejde název změnit,
    proto může být kategorie bezpečně sdílena mnoha transakcemi.
    """

    name: str

    def __post_init__(self) -> None:
        """Ochrana platnosti dat: název nesmí být prázdný."""
        if not self.name.strip():
            raise ValueError("Název kategorie nesmí být prázdný.")