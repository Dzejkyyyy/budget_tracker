"""Spuštění: python main.py"""

from pathlib import Path

from budget_app.storage import JsonLedgerRepository, create_default_ledger
from budget_app.ui.app import BudgetApp


DATA_FILE = Path(__file__).parent / "data" / "budget.json"


def main() -> None:
    repository = JsonLedgerRepository(DATA_FILE)
    # při prvním spuštění soubor ještě není, tak vezmu výchozí data
    ledger = repository.load() if repository.exists() else create_default_ledger()
    BudgetApp(ledger, repository).mainloop()


if __name__ == "__main__":
    main()