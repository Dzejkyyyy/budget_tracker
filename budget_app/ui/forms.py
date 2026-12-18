"""Formuláře pro příjem, výdaj a převod + převod českého data a částek."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, ClassVar

import customtkinter as ctk

from budget_app.ledger import Ledger
from budget_app.models import (
    Category, CategoryKind, Expense, Income, InvestmentAccount, Movement, Transfer,
)


# ===== Datum a částky po česku =====================================
# uživatel píše 1. 9. 2026 a 249,90, v kódu je date a Decimal


def format_date(day: date) -> str:
    """date(2026, 9, 1) -> '1. 9. 2026'"""
    return f"{day.day}. {day.month}. {day.year}"


def parse_date(text: str) -> date:
    """'1. 9. 2026' nebo '1.9.2026' -> date(2026, 9, 1)"""
    cleaned = text.replace(" ", "")
    try:
        return datetime.strptime(cleaned, "%d.%m.%Y").date()
    except ValueError:
        raise ValueError("Datum zadej ve tvaru 1. 9. 2026.") from None


def format_money(amount: Decimal) -> str:
    """Decimal('12345.5') -> '12 345,50 Kč'"""
    return f"{amount:,.2f} Kč".replace(",", " ").replace(".", ",")


def parse_amount(text: str) -> Decimal:
    """'1 234,50' -> Decimal('1234.50'); částka musí být kladná."""
    cleaned = text.replace(" ", "").replace("\u00a0", "").replace(",", ".")
    try:
        amount = Decimal(cleaned)
    except InvalidOperation:
        raise ValueError("Částka musí být číslo, např. 249,90.") from None
    if amount <= 0:
        raise ValueError("Částka musí být kladná.")
    return amount


# ===== Formuláře ===================================================


SaveCallback = Callable[[Movement, bool], None]


class MovementForm(ctk.CTkToplevel, ABC):
    """Okno s formulářem. Částka, datum a popis jsou společné pro všechny.

    Postup uložení je tady jednou a potomci doplní jen to, čím se liší
    (_build_fields, _fill, _create). Tomu se říká šablonová metoda.
    """

    title_text: ClassVar[str] = "Pohyb"

    def __init__(
        self, master: Any, ledger: Ledger, on_save: SaveCallback, existing: Movement | None = None
    ) -> None:
        super().__init__(master)
        self._ledger = ledger
        self._on_save = on_save
        self._existing = existing
        self.title(("Upravit: " if existing else "Nový: ") + self.title_text)
        self.grab_set()  # dokud je formulář otevřený, hlavní okno nereaguje

        self._amount = self._add_entry("Částka (Kč)")
        self._day = self._add_entry("Datum")
        self._build_fields()
        self._description = self._add_entry("Popis (nepovinné)")
        self._error = ctk.CTkLabel(self, text="", text_color="red")
        self._error.pack(padx=20)
        ctk.CTkButton(self, text="Uložit", command=self._submit).pack(padx=20, pady=15)

        if existing:
            self._amount.insert(0, str(existing.amount).replace(".", ","))
            self._day.insert(0, format_date(existing.occurred_on))
            self._description.insert(0, existing.description)
            self._fill(existing)
        else:
            self._day.insert(0, format_date(date.today()))
        self._amount.focus()
        self.bind("<Return>", lambda _event: self._submit())

    # --- tohle si doplní každý potomek ---

    @abstractmethod
    def _build_fields(self) -> None:
        """Pole, která má jen tenhle druh pohybu."""

    @abstractmethod
    def _fill(self, existing: Movement) -> None:
        """Při úpravě vyplní ta pole podle existujícího pohybu."""

    @abstractmethod
    def _create(self, amount: Decimal, day: date, description: str, movement_id: str | None) -> Movement:
        """Z vyplněných hodnot udělá Income / Expense / Transfer."""

    # --- pomocné metody ---

    def _add_entry(self, label: str) -> ctk.CTkEntry:
        ctk.CTkLabel(self, text=label).pack(anchor="w", padx=20, pady=(10, 0))
        entry = ctk.CTkEntry(self, width=260)
        entry.pack(padx=20)
        return entry

    def _add_choice(self, label: str, values: list[str]) -> ctk.CTkOptionMenu:
        ctk.CTkLabel(self, text=label).pack(anchor="w", padx=20, pady=(10, 0))
        menu = ctk.CTkOptionMenu(self, values=values or ["—"], width=260)
        menu.pack(padx=20)
        return menu

    def _account_names(self, investment: bool | None = None) -> list[str]:
        # investment=False -> bez XTB a Crypto (tam výdaj nejde)
        return [
            a.name for a in self._ledger.accounts
            if investment is None or isinstance(a, InvestmentAccount) == investment
        ]

    # --- uložení (stejné pro všechny formuláře) ---

    def _submit(self) -> None:
        try:
            movement = self._create(
                parse_amount(self._amount.get()),
                parse_date(self._day.get()),
                self._description.get().strip(),
                self._existing.id if self._existing else None,
            )
            self._on_save(movement, self._existing is None)
        except ValueError as error:
            self._error.configure(text=str(error))
            return
        self.destroy()


class CategorizedForm(MovementForm):
    """Společný předek pro příjem a výdaj, oba mají účet a kategorii."""

    category_kind: ClassVar[CategoryKind]
    movement_class: ClassVar[type[Income] | type[Expense]]

    def _build_fields(self) -> None:
        self._account = self._add_choice("Účet", self._account_names(investment=False))
        self._category = self._add_choice("Kategorie", self._category_names())
        ctk.CTkButton(self, text="+ Nová kategorie", fg_color="gray", command=self._new_category).pack(pady=5)

    def _fill(self, existing: Movement) -> None:
        assert isinstance(existing, (Income, Expense))
        self._account.set(existing.account_name)
        self._category.set(existing.category.name)

    def _create(self, amount: Decimal, day: date, description: str, movement_id: str | None) -> Movement:
        extra = {"id": movement_id} if movement_id else {}
        return self.movement_class(
            amount=amount,
            occurred_on=day,
            description=description,
            account_name=self._account.get(),
            category=Category(self._category.get(), self.category_kind),
            **extra,
        )

    def _category_names(self) -> list[str]:
        return [c.name for c in self._ledger.categories_of(self.category_kind)]

    def _new_category(self) -> None:
        name = ctk.CTkInputDialog(text="Název nové kategorie:", title="Nová kategorie").get_input()
        if name and name.strip():
            self._ledger.add_category(Category(name.strip(), self.category_kind))
            self._category.configure(values=self._category_names())
            self._category.set(name.strip())


class IncomeForm(CategorizedForm):
    title_text = "➕ Příjem"
    category_kind = CategoryKind.INCOME
    movement_class = Income


class ExpenseForm(CategorizedForm):
    title_text = "➖ Výdaj"
    category_kind = CategoryKind.EXPENSE
    movement_class = Expense


class TransferForm(MovementForm):
    title_text = "↔ Převod"

    def _build_fields(self) -> None:
        names = self._account_names()
        self._from = self._add_choice("Z účtu", names)
        self._to = self._add_choice("Na účet", names)
        if len(names) > 1:
            self._to.set(names[1])

    def _fill(self, existing: Movement) -> None:
        assert isinstance(existing, Transfer)
        self._from.set(existing.from_account)
        self._to.set(existing.to_account)

    def _create(self, amount: Decimal, day: date, description: str, movement_id: str | None) -> Movement:
        extra = {"id": movement_id} if movement_id else {}
        return Transfer(
            amount=amount, occurred_on=day, description=description,
            from_account=self._from.get(), to_account=self._to.get(), **extra,
        )


# při úpravě podle typu pohybu poznám, jaký formulář otevřít
FORM_FOR: dict[type[Movement], type[MovementForm]] = {
    Income: IncomeForm,
    Expense: ExpenseForm,
    Transfer: TransferForm,
}