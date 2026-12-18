"""Ukládání do JSON a výchozí data, když aplikaci spouštím poprvé."""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from budget_app.ledger import Ledger
from budget_app.models import (
    Account, BankAccount, CashAccount, Category, CategoryKind, Expense, Income,
    InvestmentAccount, Movement, Transfer,
)


# ===== Ukládání do JSON ============================================


# jaký text v souboru odpovídá jaké třídě účtu
ACCOUNT_TYPES: dict[str, type[Account]] = {
    "cash": CashAccount,
    "bank": BankAccount,
    "investment": InvestmentAccount,
}


class JsonLedgerRepository:
    """Uloží celý Ledger do JSON souboru a umí ho zase načíst.

    Jak vypadá soubor, ví jen tahle třída (SRP). Kdybych chtěl místo
    JSON databázi, měním jen tady.
    """

    def __init__(self, path: Path) -> None:
        self._path = path

    def exists(self) -> bool:
        return self._path.exists()

    def save(self, ledger: Ledger) -> None:
        data = {
            "accounts": [self._account_to_dict(a) for a in ledger.accounts],
            "categories": [{"name": c.name, "kind": c.kind.value} for c in ledger.categories],
            "movements": [self._movement_to_dict(m) for m in ledger.movements],
        }
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def load(self) -> Ledger:
        data = json.loads(self._path.read_text(encoding="utf-8"))
        ledger = Ledger()
        for item in data["accounts"]:
            ledger.add_account(self._account_from_dict(item))
        for item in data["categories"]:
            ledger.add_category(Category(item["name"], CategoryKind(item["kind"])))
        for item in data["movements"]:
            ledger.add_movement(self._movement_from_dict(item))
        return ledger

    # --- účty ---

    @staticmethod
    def _account_to_dict(account: Account) -> dict[str, Any]:
        type_name = next(k for k, cls in ACCOUNT_TYPES.items() if type(account) is cls)
        return {
            "type": type_name,
            "name": account.name,
            "opening_date": account.opening_date.isoformat(),
            "opening_balance": str(account.opening_balance),
        }

    @staticmethod
    def _account_from_dict(item: dict[str, Any]) -> Account:
        account_class = ACCOUNT_TYPES[item["type"]]
        return account_class(
            name=item["name"],
            opening_date=date.fromisoformat(item["opening_date"]),
            opening_balance=Decimal(item["opening_balance"]),
        )

    # --- pohyby (částky ukládám jako text, aby z Decimal nebyl float) ---

    @staticmethod
    def _movement_to_dict(movement: Movement) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": movement.id,
            "amount": str(movement.amount),
            "occurred_on": movement.occurred_on.isoformat(),
            "description": movement.description,
        }
        match movement:
            case Income() | Expense():
                data["type"] = "income" if isinstance(movement, Income) else "expense"
                data["account"] = movement.account_name
                data["category"] = movement.category.name
            case Transfer():
                data["type"] = "transfer"
                data["from"] = movement.from_account
                data["to"] = movement.to_account
        return data

    @staticmethod
    def _movement_from_dict(item: dict[str, Any]) -> Movement:
        common: dict[str, Any] = {
            "id": item["id"],
            "amount": Decimal(item["amount"]),
            "occurred_on": date.fromisoformat(item["occurred_on"]),
            "description": item["description"],
        }
        match item["type"]:
            case "income":
                category = Category(item["category"], CategoryKind.INCOME)
                return Income(account_name=item["account"], category=category, **common)
            case "expense":
                category = Category(item["category"], CategoryKind.EXPENSE)
                return Expense(account_name=item["account"], category=category, **common)
            case "transfer":
                return Transfer(from_account=item["from"], to_account=item["to"], **common)
            case unknown:
                raise ValueError(f"Neznámý typ pohybu: {unknown!r}")


# ===== Výchozí data ================================================


START = date(2026, 11, 1)

EXPENSE_CATEGORIES = ("Jídlo", "Kebab", "Doprava", "Bydlení", "Zábava", "Zdraví", "Služby", "Ostatní")
INCOME_CATEGORIES = ("Brigáda", "Stipendium", "Kapesné")


def create_default_ledger() -> Ledger:
    """Moje účty se zůstatky k 1. 11. 2026 a moje kategorie."""
    ledger = Ledger()
    ledger.add_account(BankAccount(name="KB", opening_date=START, opening_balance=Decimal("10000")))
    ledger.add_account(BankAccount(name="Revolut", opening_date=START))
    ledger.add_account(BankAccount(name="ISIC", opening_date=START, opening_balance=Decimal("150")))
    ledger.add_account(CashAccount(name="Hotovost", opening_date=START, opening_balance=Decimal("15000")))
    ledger.add_account(InvestmentAccount(name="XTB", opening_date=START, opening_balance=Decimal("50000")))
    ledger.add_account(
        InvestmentAccount(name="Revolut Crypto", opening_date=START, opening_balance=Decimal("10000"))
    )
    for name in EXPENSE_CATEGORIES:
        ledger.add_category(Category(name, CategoryKind.EXPENSE))
    for name in INCOME_CATEGORIES:
        ledger.add_category(Category(name, CategoryKind.INCOME))
    return ledger