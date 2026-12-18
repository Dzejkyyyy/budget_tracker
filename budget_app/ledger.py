"""Ledger - tady jsou uložené všechny účty, kategorie a pohyby."""

from datetime import date
from decimal import Decimal

from budget_app.models import Account, Category, CategoryKind, Expense, Income, Movement


class Ledger:
    """Hlavní kniha. Drží účty, kategorie a pohyby a hlídá pravidla.

    Seznamy mám schované (podtržítko na začátku) a ven dávám jen tuple,
    takže je nikdo nezmění mimo metody téhle třídy -> zapouzdření.
    Grafy počítá reports.py a ukládání řeší storage.py, aby tahle
    třída nedělala všechno najednou (SRP).
    """

    def __init__(self) -> None:
        self._accounts: dict[str, Account] = {}
        self._categories: set[Category] = set()
        self._movements: list[Movement] = []

    # --- čtení ---

    @property
    def accounts(self) -> tuple[Account, ...]:
        return tuple(self._accounts.values())

    @property
    def categories(self) -> tuple[Category, ...]:
        return tuple(sorted(self._categories, key=lambda c: c.name))

    def categories_of(self, kind: CategoryKind) -> tuple[Category, ...]:
        # ve formuláři výdaje chci jen kategorie výdajů
        return tuple(c for c in self.categories if c.kind is kind)

    @property
    def movements(self) -> tuple[Movement, ...]:
        return tuple(sorted(self._movements, key=lambda m: m.occurred_on))

    def get_account(self, name: str) -> Account:
        try:
            return self._accounts[name]
        except KeyError:
            raise ValueError(f"Účet {name!r} neexistuje.") from None

    def get_movement(self, movement_id: str) -> Movement:
        for movement in self._movements:
            if movement.id == movement_id:
                return movement
        raise ValueError("Pohyb neexistuje.")

    # --- změny ---

    def add_account(self, account: Account) -> None:
        if account.name in self._accounts:
            raise ValueError(f"Účet {account.name!r} už existuje.")
        self._accounts[account.name] = account

    def update_account(self, account: Account) -> None:
        # účet najdu podle jména a vyměním (Account je taky frozen)
        self.get_account(account.name)
        self._accounts[account.name] = account


    def add_category(self, category: Category) -> None:
        self._categories.add(category)

    def remove_category(self, category: Category) -> None:
        # kategorii, kterou nějaký pohyb používá, smazat nejde
        for movement in self._movements:
            if isinstance(movement, (Income, Expense)) and movement.category == category:
                raise ValueError(f"Kategorii {category.name!r} používá některý pohyb.")
        self._categories.discard(category)

    def add_movement(self, movement: Movement) -> None:
        self._validate(movement)
        self._movements.append(movement)

    def update_movement(self, movement: Movement) -> None:
        # pohyby jsou frozen, takže starý vyměním za nový se stejným id
        # kontrola je před výměnou, takže špatná úprava nic nerozbije
        old = self.get_movement(movement.id)
        self._validate(movement)
        self._movements[self._movements.index(old)] = movement

    def remove_movement(self, movement_id: str) -> None:
        self._movements.remove(self.get_movement(movement_id))

    # --- zůstatky ---

    def balance_on(self, account_name: str, day: date) -> Decimal:
        """Zůstatek jednoho účtu na konci dne."""
        return self.get_account(account_name).balance_on(day, self._movements)

    def total_balance_on(self, day: date) -> Decimal:
        """Součet všech účtů, které k tomu dni už existovaly."""
        return sum(
            (
                account.balance_on(day, self._movements)
                for account in self._accounts.values()
                if account.opening_date <= day
            ),
            Decimal(0),
        )

    # --- kontrola ---

    def _validate(self, movement: Movement) -> None:
        """Když pohyb nesedí (účet, kategorie), vyhodí ValueError."""
        for name in movement.account_names():
            if not self.get_account(name).accepts(movement):
                raise ValueError(f"Účet {name!r} tento pohyb nepřijímá.")
        if isinstance(movement, (Income, Expense)):
            if movement.category not in self._categories:
                raise ValueError(f"Kategorie {movement.category.name!r} neexistuje.")
            expected = CategoryKind.INCOME if isinstance(movement, Income) else CategoryKind.EXPENSE
            if movement.category.kind is not expected:
                raise ValueError("Kategorie neodpovídá druhu pohybu.")