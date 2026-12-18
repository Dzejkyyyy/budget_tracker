"""Hlavní okno aplikace."""

import customtkinter as ctk

from budget_app.ledger import Ledger
from budget_app.models import Account, Movement
from budget_app.reports import ReportService
from budget_app.storage import JsonLedgerRepository
from budget_app.ui.tabs import AccountsTab, BaseTab, ChartsTab, OverviewTab, TransactionsTab


class BudgetApp(ctk.CTk):
    """Hlavní okno se záložkami.

    Po každé změně uloží data do souboru a obnoví všechny záložky.
    Ledger a úložiště dostane z main.py, sám si je nevytváří (DIP).
    """

    def __init__(self, ledger: Ledger, repository: JsonLedgerRepository) -> None:
        super().__init__()
        self.title("Rozpočet")
        self.geometry("1150x650")
        self.ledger = ledger
        self.report = ReportService(ledger)
        self._repository = repository

        tabview = ctk.CTkTabview(self)
        tabview.pack(fill="both", expand=True, padx=10, pady=10)
        self._tabs: list[BaseTab] = []
        tabs = (("Transakce", TransactionsTab), ("Přehled", OverviewTab), ("Grafy", ChartsTab), ("Účty", AccountsTab))
        for title, tab_class in tabs:
            tab = tab_class(tabview.add(title), self)
            tab.pack(fill="both", expand=True)
            self._tabs.append(tab)
        self._refresh_all()

    def save_movement(self, movement: Movement, is_new: bool) -> None:
        # když je pohyb špatně, ValueError zachytí formulář a ukáže ho
        if is_new:
            self.ledger.add_movement(movement)
        else:
            self.ledger.update_movement(movement)
        self._data_changed()

    def delete_movement(self, movement_id: str) -> None:
        self.ledger.remove_movement(movement_id)
        self._data_changed()

    def save_account(self, account: Account, is_new: bool) -> None:
        if is_new:
            self.ledger.add_account(account)
        else:
            self.ledger.update_account(account)
        self._data_changed()

    def _data_changed(self) -> None:
        self._repository.save(self.ledger)
        self._refresh_all()

    def _refresh_all(self) -> None:
        for tab in self._tabs:  # každá záložka se obnoví po svém (polymorfismus)
            tab.refresh()