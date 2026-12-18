"""Záložky okna (Transakce, Přehled, Grafy, Účty) a tabulka, kterou používají."""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from tkinter import messagebox, ttk
from typing import Any, Protocol

import customtkinter as ctk
from matplotlib.axes import Axes
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from budget_app.ledger import Ledger
from budget_app.models import (
    Account, BankAccount, CashAccount, CategoryKind, Expense, Income, InvestmentAccount, Month, Movement, Transfer,
)
from budget_app.reports import ReportService, Summary
from budget_app.ui.forms import (
    FORM_FOR, ExpenseForm, IncomeForm, MovementForm, TransferForm, format_date, format_money, parse_amount,
    parse_date,
)


# ===== Základ záložek ==============================================


class AppController(Protocol):
    """Seznam toho, co záložky potřebují od hlavního okna.

    Záložky neznají přímo BudgetApp, jen tenhle popis (DIP). A je v něm
    jen to nutné, nic navíc (ISP).
    """

    ledger: Ledger
    report: ReportService

    def save_movement(self, movement: Movement, is_new: bool) -> None: ...

    def delete_movement(self, movement_id: str) -> None: ...


    def save_account(self, account: Account, is_new: bool) -> None: ...

class BaseTab(ctk.CTkFrame, ABC):
    """Společný předek všech záložek (abstraktní).

    Okno po každé změně zavolá refresh() na všech záložkách a je mu
    jedno, jestli je v ní tabulka nebo graf -> polymorfismus.
    """

    def __init__(self, master: ctk.CTkFrame, app: AppController) -> None:
        super().__init__(master, fg_color="transparent")
        self._app = app

    @abstractmethod
    def refresh(self) -> None:
        """Překreslí záložku podle aktuálních dat."""


# ===== Tabulka =====================================================


class Table(ttk.Treeview):
    """Tabulka (CustomTkinter žádnou nemá, tak používám ttk.Treeview).

    Zbytek aplikace jen volá set_rows() a nemusí řešit, jak Treeview funguje.
    """

    def __init__(self, master: Any, columns: Sequence[str], height: int = 12, text_columns: int = 1) -> None:
        super().__init__(master, show="headings", height=height)
        self._text_columns = text_columns
        self.tag_configure("bold", font=("", 10, "bold"))
        self.set_columns(columns)

    def set_columns(self, columns: Sequence[str]) -> None:
        # text zarovnám doleva, částky doprava
        self.configure(columns=list(columns))
        for index, name in enumerate(columns):
            self.heading(name, text=name)
            self.column(name, anchor="w" if index < self._text_columns else "e", width=110)

    def set_rows(self, rows: Sequence[tuple[str, Sequence[str], bool]]) -> None:
        """Smaže staré řádky a vloží nové. Řádek = (id, hodnoty, tučně?)."""
        self.delete(*self.get_children())
        for row_id, values, bold in rows:
            self.insert("", "end", iid=row_id, values=list(values), tags=("bold",) if bold else ())


# ===== Záložka Transakce ===========================================


ALL = "Vše"


class TransactionsTab(BaseTab):
    """Seznam pohybů, filtr podle měsíce a tlačítka pro rychlé přidání."""

    def __init__(self, master: ctk.CTkFrame, app: AppController) -> None:
        super().__init__(master, app)
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=5)
        for form in (IncomeForm, ExpenseForm, TransferForm):
            ctk.CTkButton(
                bar, text=form.title_text, width=110, command=lambda f=form: self._open(f)
            ).pack(side="left", padx=5)
        self._month = ctk.CTkOptionMenu(bar, values=[ALL], command=lambda _: self.refresh())
        self._month.pack(side="right", padx=5)
        ctk.CTkLabel(bar, text="Měsíc:").pack(side="right")

        self._table = Table(self, ["Datum", "Typ", "Účet", "Kategorie", "Popis", "Částka"], height=18, text_columns=5)
        self._table.pack(fill="both", expand=True, padx=5)
        self._table.bind("<Double-1>", lambda _event: self._edit())

        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", pady=5)
        ctk.CTkButton(actions, text="Upravit", command=self._edit).pack(side="left", padx=5)
        ctk.CTkButton(actions, text="Smazat", fg_color="#b03a2e", command=self._delete).pack(side="left")

    def refresh(self) -> None:
        months = [str(m) for m in reversed(self._app.report.months(date.today()))]
        self._month.configure(values=[ALL, *months])
        selected = self._month.get()
        rows = [
            (m.id, self._describe(m), False)
            for m in reversed(self._app.ledger.movements)
            if selected == ALL or str(Month.of(m.occurred_on)) == selected
        ]
        self._table.set_rows(rows)

    @staticmethod
    def _describe(movement: Movement) -> tuple[str, ...]:
        # co z pohybu ukázat v řádku tabulky
        day = format_date(movement.occurred_on)
        match movement:
            case Income():
                return (day, "➕ Příjem", movement.account_name, movement.category.name,
                        movement.description, format_money(movement.amount))
            case Expense():
                return (day, "➖ Výdaj", movement.account_name, movement.category.name,
                        movement.description, format_money(-movement.amount))
            case Transfer():
                return (day, "↔ Převod", f"{movement.from_account} → {movement.to_account}", "",
                        movement.description, format_money(movement.amount))
        return (day, "?", "", "", "", "")

    def _open(self, form: type[MovementForm], existing: Movement | None = None) -> None:
        form(self, self._app.ledger, self._app.save_movement, existing)

    def _selected(self) -> Movement | None:
        selection = self._table.selection()
        return self._app.ledger.get_movement(selection[0]) if selection else None

    def _edit(self) -> None:
        movement = self._selected()
        if movement:
            self._open(FORM_FOR[type(movement)], movement)

    def _delete(self) -> None:
        movement = self._selected()
        if movement and messagebox.askyesno("Smazat", "Opravdu smazat vybraný pohyb?"):
            self._app.delete_movement(movement.id)


# ===== Záložka Přehled =============================================


class OverviewTab(BaseTab):
    """Tabulka zisk/ztráta a tabulka zůstatků, po měsících + řádek za rok."""

    def __init__(self, master: ctk.CTkFrame, app: AppController) -> None:
        super().__init__(master, app)
        ctk.CTkLabel(self, text="Zisk a ztráta", font=("", 16, "bold")).pack(anchor="w", padx=5)
        self._summary = Table(self, ["Období", "Příjmy", "Výdaje", "Zisk / ztráta", "Na investice"], height=8)
        self._summary.pack(fill="x", padx=5)
        balances_title = ctk.CTkLabel(self, text="Zůstatky na konci období", font=("", 16, "bold"))
        balances_title.pack(anchor="w", padx=5, pady=(15, 0))
        self._balances = Table(self, ["Období"], height=8)
        self._balances.pack(fill="x", padx=5)

    def refresh(self) -> None:
        report = self._app.report
        account_names = [a.name for a in self._app.ledger.accounts]
        self._balances.set_columns(["Období", *account_names, "Celkem"])

        summary_rows: list[tuple[str, list[str], bool]] = []
        balance_rows: list[tuple[str, list[str], bool]] = []
        months = report.months(date.today())
        for index, month in enumerate(months):
            s = report.monthly_summary(month)
            summary_rows.append((str(month), self._summary_values(s), False))
            balances = report.month_end_balances(month)
            balance_rows.append((str(month), self._balance_values(str(month), balances), False))

            is_last_of_year = index == len(months) - 1 or months[index + 1].year != month.year
            if is_last_of_year:  # za posledním měsícem roku přidám řádek za celý rok
                y = report.yearly_summary(month.year)
                summary_rows.append((y.label, self._summary_values(y), True))
                balance_rows.append((y.label, self._balance_values(y.label, balances), True))
        self._summary.set_rows(summary_rows)
        self._balances.set_rows(balance_rows)

    @staticmethod
    def _summary_values(s: Summary) -> list[str]:
        return [s.label, format_money(s.income), format_money(s.expense),
                format_money(s.profit), format_money(s.invested)]

    @staticmethod
    def _balance_values(label: str, balances: dict[str, Decimal]) -> list[str]:
        return [label, *(format_money(v) for v in balances.values()), format_money(sum(balances.values(), Decimal(0)))]


# ===== Záložka Grafy ===============================================


GREEN, RED = "#2e8b57", "#c0392b"


class ChartsTab(BaseTab):
    """Oba grafy najednou: vlevo svíčky, vpravo příjmy a výdaje podle kategorií."""

    def __init__(self, master: ctk.CTkFrame, app: AppController) -> None:
        super().__init__(master, app)
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x")
        ctk.CTkLabel(bar, text="Měsíc pro rozpad:").pack(side="left", padx=5)
        self._month = ctk.CTkOptionMenu(bar, values=["—"], command=lambda _: self.refresh())
        self._month.pack(side="left")

        self._figure = Figure(figsize=(11, 5), dpi=80, layout="constrained")
        self._candles_ax, self._breakdown_ax = self._figure.subplots(1, 2)
        self._chart_canvas = FigureCanvasTkAgg(self._figure, master=self)
        self._chart_canvas.get_tk_widget().pack(fill="both", expand=True)

    def refresh(self) -> None:
        months = self._app.report.months(date.today())
        labels = [str(m) for m in months]
        self._month.configure(values=labels)
        if self._month.get() not in labels:
            self._month.set(labels[-1])
        selected = months[labels.index(self._month.get())]

        self._draw_candles(self._candles_ax, months)
        self._draw_breakdown(self._breakdown_ax, selected)
        self._chart_canvas.draw_idle()

    def _draw_candles(self, ax: Axes, months: list[Month]) -> None:
        # matplotlib svíčky neumí, tak kreslím sloupec od open do close
        ax.clear()
        candles = self._app.report.profit_candles(months)
        for x, candle in enumerate(candles):
            low = min(candle.open, candle.close)
            height = abs(candle.close - candle.open) or 1  # nulová změna = tenká čárka
            ax.bar(x, float(height), bottom=float(low), width=0.6,
                   color=GREEN if candle.is_rising else RED)
        ax.axhline(0, color="gray", linewidth=0.8)
        ax.set_xticks(range(len(candles)), [str(c.month) for c in candles])
        ax.set_title("Kumulovaný zisk / ztráta (Kč)", fontsize=11)

    def _draw_breakdown(self, ax: Axes, month: Month) -> None:
        # dva sloupce poskládané z kategorií, největší dole
        ax.clear()
        for x, (kind, color) in enumerate(((CategoryKind.INCOME, GREEN), (CategoryKind.EXPENSE, RED))):
            bottom = 0.0
            for category, total in self._app.report.category_breakdown(month, kind):
                value = float(total)
                ax.bar(x, value, bottom=bottom, width=0.8, color=color, edgecolor="white")
                ax.text(x, bottom + value / 2, f"{category.name} {total:,.0f}".replace(",", " "),
                        ha="center", va="center", color="white", fontsize=8)
                bottom += value
        ax.set_xticks([0, 1], ["Příjmy", "Výdaje"])
        ax.set_title(f"Příjmy a výdaje podle kategorií, {month}", fontsize=11)



# ===== Záložka Účty ================================================


# druh účtu v nabídce -> třída (text beru z ClassVar kind)
ACCOUNT_CLASSES: dict[str, type[Account]] = {
    cls.kind: cls for cls in (BankAccount, CashAccount, InvestmentAccount)
}


class AccountsTab(BaseTab):
    """Přehled účtů, přidání nového účtu a změna počátečního zůstatku."""

    def __init__(self, master: ctk.CTkFrame, app: AppController) -> None:
        super().__init__(master, app)
        self._table = Table(self, ["Účet", "Druh", "Od", "Počáteční zůstatek", "Zůstatek dnes"],
                            height=10, text_columns=3)
        self._table.pack(fill="x", padx=5, pady=5)
        self._table.bind("<<TreeviewSelect>>", lambda _event: self._load_selected())

        form = ctk.CTkFrame(self)
        form.pack(fill="x", padx=5, pady=10)
        self._name = self._entry(form, "Název", 0)
        self._kind = ctk.CTkOptionMenu(form, values=list(ACCOUNT_CLASSES))
        ctk.CTkLabel(form, text="Druh").grid(row=0, column=1, padx=5, sticky="w")
        self._kind.grid(row=1, column=1, padx=5)
        self._balance = self._entry(form, "Počáteční zůstatek", 2)
        self._day = self._entry(form, "Od data", 3)
        ctk.CTkButton(form, text="Přidat účet", command=lambda: self._save(is_new=True)).grid(row=1, column=4, padx=5)
        ctk.CTkButton(form, text="Uložit změnu", command=lambda: self._save(is_new=False)).grid(row=1, column=5, padx=5)
        self._error = ctk.CTkLabel(form, text="", text_color="red")
        self._error.grid(row=2, column=0, columnspan=6, sticky="w", padx=5)

    @staticmethod
    def _entry(form: ctk.CTkFrame, label: str, column: int) -> ctk.CTkEntry:
        ctk.CTkLabel(form, text=label).grid(row=0, column=column, padx=5, sticky="w")
        entry = ctk.CTkEntry(form, width=160)
        entry.grid(row=1, column=column, padx=5)
        return entry

    def refresh(self) -> None:
        today = date.today()
        rows = [
            (a.name, [a.name, a.kind, format_date(a.opening_date), format_money(a.opening_balance),
                      format_money(self._app.ledger.balance_on(a.name, today))], False)
            for a in self._app.ledger.accounts
        ]
        self._table.set_rows(rows)

    def _load_selected(self) -> None:
        # po kliknutí na řádek předvyplním formulář
        selection = self._table.selection()
        if not selection:
            return
        account = self._app.ledger.get_account(selection[0])
        balance = str(account.opening_balance).replace(".", ",")
        for entry, value in ((self._name, account.name), (self._balance, balance),
                             (self._day, format_date(account.opening_date))):
            entry.delete(0, "end")
            entry.insert(0, value)
        self._kind.set(account.kind)

    def _save(self, is_new: bool) -> None:
        try:
            name = self._name.get().strip()
            balance = self._balance.get().strip()
            # prázdné nebo nulové pole = 0 Kč (parse_amount nulu nepovolí)
            opening_balance = parse_amount(balance) if balance.strip("0, ") else Decimal(0)
            opening_date = parse_date(self._day.get())
            if is_new:
                account = ACCOUNT_CLASSES[self._kind.get()](
                    name=name, opening_date=opening_date, opening_balance=opening_balance)
            else:
                # druh se u existujícího účtu nemění, jen zůstatek a datum
                old = self._app.ledger.get_account(name)
                account = replace(old, opening_date=opening_date, opening_balance=opening_balance)
            self._app.save_account(account, is_new)
        except ValueError as error:
            self._error.configure(text=str(error))
            return
        self._error.configure(text="")