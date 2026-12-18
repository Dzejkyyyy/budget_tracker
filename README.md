# Budget Tracker

Desktopová aplikace pro sledování osobních financí, semestrální práce z předmětu OOP.
Eviduje příjmy, výdaje a převody mezi více účty (banka, hotovost, investiční účty),
řadí je do kategorií a ukazuje měsíční přehledy a grafy.

## Funkce

- rychlé přidání příjmu, výdaje nebo převodu třemi tlačítky (➕ ➖ ↔)
- úprava a mazání transakcí, filtr podle měsíce
- kategorie příjmů a výdajů, nové kategorie lze přidat přímo v aplikaci
- více účtů s počátečním zůstatkem, který jde v záložce Účty změnit; investiční účty přijímají jen převody (vklady a výběry)
- tabulka zisku a ztráty po měsících a letech včetně částky převedené na investice
- tabulka zůstatků všech účtů na konci každého měsíce
- grafy: svíčkový graf kumulovaného zisku a rozpad příjmů a výdajů podle kategorií
- automatické ukládání do souboru `data/budget.json`

## Požadavky

- Python 3.12 nebo novější (vyvíjeno na 3.15)
- knihovny ze souboru `requirements.txt` (customtkinter, matplotlib, pytest)

## Instalace

```
git clone https://github.com/Dzejkyyyy/budget_tracker.git
cd budget_tracker
python -m venv .venv
.venv\Scripts\activate        # Windows (na macOS/Linuxu: source .venv/bin/activate)
pip install -r requirements.txt
```

## Spuštění

```
python main.py
```

Při prvním spuštění se vytvoří výchozí účty a kategorie. Data se ukládají po každé změně.

## Testy

```
python -m pytest
```

## Struktura projektu

```
budget_tracker/
├── main.py                # vstupní bod: načte data a otevře okno
├── budget_app/
│   ├── models.py          # doménové třídy: Category, Month, Movement, Income, Expense, Transfer, Account + podtřídy
│   ├── ledger.py          # Ledger: evidence a kontrola pravidel
│   ├── reports.py         # ReportService: výpočty pro tabulky a grafy
│   ├── storage.py         # ukládání do JSON a výchozí data
│   └── ui/
│       ├── app.py         # hlavní okno
│       ├── tabs.py        # záložky Transakce, Přehled, Grafy, Účty
│       └── forms.py       # formuláře (šablonová metoda) a český zápis data a částek
├── tests/                 # testy pytest
├── requirements.txt
└── README.md
```

## Použité principy OOP a SOLID

- **Zapouzdření:** `Ledger` drží data v soukromých atributech a mění je jen přes metody s kontrolou pravidel.
- **Dědičnost:** `Movement` → `Income`, `Expense`, `Transfer`; `Account` → `CashAccount`, `BankAccount`, `InvestmentAccount`.
- **Polymorfismus:** každý pohyb sám určuje svůj vliv na zůstatek (`effect_on`), každá záložka se sama překreslí (`refresh`).
- **Abstrakce:** abstraktní třídy `Movement`, `BaseTab`, `MovementForm`.
- **SRP:** evidence (`ledger.py`), výpočty (`reports.py`) a ukládání (`storage.py`) jsou oddělené.
- **OCP:** nový druh účtu nebo pohybu se přidá novou podtřídou.
- **DIP:** závislosti se předávají konstruktorem (`ReportService(ledger)`, `BudgetApp(ledger, repository)`).