import csv
import os
from datetime import datetime

TRANSACTIONS_FILE = "transactions.csv"
BUDGETS_FILE = "budgets.csv"

DEFAULT_CATEGORIES = {
    "Food",
    "Travel",
    "Study",
    "Rent",
    "Entertainment",
    "Utilities",
    "Other",
}


def get_valid_float(prompt: str, allow_zero: bool = False) -> float:
    """Safely read and validate a floating-point number from user input."""
    while True:
        raw = input(prompt).strip()
        try:
            value = float(raw)
            if allow_zero and value < 0:
                print("Error: Amount cannot be negative. Try again.")
            elif not allow_zero and value <= 0:
                print("Error: Amount must be greater than 0. Try again.")
            else:
                return round(value, 2)
        except ValueError:
            print("Error: Please enter a valid numeric value (e.g., 250 or 1200.50).")


def get_valid_date(prompt: str) -> str:
    """Validate YYYY-MM-DD date format; default to today's date if left blank."""
    today_str = datetime.now().strftime("%Y-%m-%d")
    while True:
        raw = input(f"{prompt} [default: {today_str}]: ").strip()
        if raw == "":
            return today_str
        try:
            parsed = datetime.strptime(raw, "%Y-%m-%d")
            return parsed.strftime("%Y-%m-%d")
        except ValueError:
            print("Error: Invalid date format. Please use YYYY-MM-DD (e.g., 2026-11-30).")


def get_valid_month(prompt: str) -> str:
    """Validate YYYY-MM month format."""
    while True:
        raw = input(prompt).strip()
        try:
            parsed = datetime.strptime(raw, "%Y-%m")
            return parsed.strftime("%Y-%m")
        except ValueError:
            print("Error: Invalid month format. Please use YYYY-MM (e.g., 2026-11).")


def load_transactions(filename: str = TRANSACTIONS_FILE) -> list[dict]:
    """Load transactions from CSV file if it exists."""
    records = []
    if not os.path.exists(filename):
        return records

    try:
        with open(filename, mode="r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                tx_type = row.get("type", "").strip().lower()
                category = row.get("category", "Other").strip()
                date_str = row.get("date", "").strip()
                note = row.get("note", "").strip()
                try:
                    amount = float(row.get("amount", 0))
                    datetime.strptime(date_str, "%Y-%m-%d")
                    if tx_type in ("income", "expense") and amount > 0:
                        records.append({
                            "date": date_str,
                            "type": tx_type,
                            "category": category,
                            "amount": round(amount, 2),
                            "note": note,
                        })
                except ValueError:
                    continue
    except OSError as e:
        print(f"Warning: Could not read {filename} ({e}). Starting fresh.")
    return records


def save_transactions(records: list[dict], filename: str = TRANSACTIONS_FILE) -> None:
    """Save all transactions to CSV file."""
    fieldnames = ["date", "type", "category", "amount", "note"]
    try:
        with open(filename, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(records)
    except OSError as e:
        print(f"Error saving transactions to {filename}: {e}")


def load_budgets(filename: str = BUDGETS_FILE) -> dict[str, float]:
    """Load category-wise monthly budget limits from CSV."""
    budgets = {}
    if not os.path.exists(filename):
        return budgets

    try:
        with open(filename, mode="r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                cat = row.get("category", "").strip()
                try:
                    limit = float(row.get("monthly_limit", 0))
                    if cat and limit >= 0:
                        budgets[cat] = round(limit, 2)
                except ValueError:
                    continue
    except OSError as e:
        print(f"Warning: Could not read {filename} ({e}).")
    return budgets


def save_budgets(budgets: dict[str, float], filename: str = BUDGETS_FILE) -> None:
    """Save category-wise monthly budget limits to CSV."""
    fieldnames = ["category", "monthly_limit"]
    try:
        with open(filename, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for cat, limit in sorted(budgets.items()):
                writer.writerow({"category": cat, "monthly_limit": limit})
    except OSError as e:
        print(f"Error saving budgets to {filename}: {e}")


def choose_category(existing_categories: set[str]) -> str:
    """Let user pick from available categories or enter a custom one."""
    all_cats = sorted(DEFAULT_CATEGORIES | existing_categories)
    print("\nAvailable Categories:")
    for idx, cat in enumerate(all_cats, start=1):
        print(f"  {idx}. {cat}")
    print(f"  {len(all_cats) + 1}. Add New Category")

    while True:
        choice = input("Select category number: ").strip()
        if choice.isdigit():
            num = int(choice)
            if 1 <= num <= len(all_cats):
                return all_cats[num - 1]
            if num == len(all_cats) + 1:
                while True:
                    new_cat = input("Enter new category name: ").strip().title()
                    if new_cat:
                        return new_cat
                    print("Category name cannot be empty.")
        print("Invalid selection. Please enter a valid option number.")


def add_transaction(records: list[dict], tx_type: str) -> None:
    """Add an income or expense entry."""
    print(f"\n--- Add {tx_type.capitalize()} ---")
    date_str = get_valid_date("Enter date (YYYY-MM-DD)")
    amount = get_valid_float(f"Enter {tx_type} amount: ")
    existing_cats = {r["category"] for r in records if r["type"] == "expense"}
    category = choose_category(existing_cats) if tx_type == "expense" else "Income"
    note = input("Enter short note (optional): ").strip()

    records.append({
        "date": date_str,
        "type": tx_type,
        "category": category,
        "amount": amount,
        "note": note,
    })
    save_transactions(records)
    print(f"{tx_type.capitalize()} of {amount:.2f} under '{category}' recorded on {date_str}.")


def set_monthly_budget(budgets: dict[str, float], records: list[dict]) -> None:
    """Set or update monthly spending limit for a category."""
    print("\n--- Set Category Monthly Budget ---")
    existing_cats = {r["category"] for r in records if r["type"] == "expense"}
    category = choose_category(existing_cats | set(budgets.keys()))
    limit = get_valid_float(f"Enter monthly budget limit for '{category}': ", allow_zero=True)
    budgets[category] = limit
    save_budgets(budgets)
    print(f"Budget for '{category}' set to {limit:.2f}/month.")


def filter_by_month(records: list[dict], month_str: str) -> list[dict]:
    """Return records matching YYYY-MM."""
    return [r for r in records if r["date"].startswith(month_str)]


def generate_monthly_report(records: list[dict], budgets: dict[str, float]) -> None:
    """Compute monthly summary, category breakdown, highest spender, and rule-based alerts."""
    if not records:
        print("\nNo transactions found yet.")
        return

    month_str = get_valid_month("Enter month to analyze (YYYY-MM, e.g., 2026-11): ")
    monthly_tx = filter_by_month(records, month_str)

    if not monthly_tx:
        print(f"\nNo records found for {month_str}.")
        return

    total_income = sum(r["amount"] for r in monthly_tx if r["type"] == "income")
    total_expense = sum(r["amount"] for r in monthly_tx if r["type"] == "expense")
    net_savings = total_income - total_expense

    category_totals: dict[str, float] = {}
    for r in monthly_tx:
        if r["type"] == "expense":
            cat = r["category"]
            category_totals[cat] = round(category_totals.get(cat, 0.0) + r["amount"], 2)

    print(f"\n================ MONTHLY REPORT ({month_str}) ================")
    print(f"Total Income   : {total_income:.2f}")
    print(f"Total Expense  : {total_expense:.2f}")
    print(f"Net Balance    : {net_savings:.2f}")

    if category_totals:
        ranked_categories: list[tuple[str, float]] = sorted(
            category_totals.items(), key=lambda item: item[1], reverse=True
        )
        top_cat, top_amt = ranked_categories[0]
        share_pct = (top_amt / total_expense * 100) if total_expense > 0 else 0.0

        print("\n--- Expense Breakdown (Highest to Lowest) ---")
        for rank, (cat, amt) in enumerate(ranked_categories, start=1):
            pct = (amt / total_expense * 100) if total_expense > 0 else 0.0
            budget_info = ""
            if cat in budgets and budgets[cat] > 0:
                budget_info = f" | Budget: {budgets[cat]:.2f}"
            print(f"  {rank}. {cat:<15} : {amt:>8.2f} ({pct:5.1f}%){budget_info}")

        print(f"\nHighest Spending Category: {top_cat} ({top_amt:.2f}, {share_pct:.1f}% of expenses)")

        print("\n--- Rule-Based Alerts & Suggestions ---")
        alerts_triggered = False

        if total_income > 0 and total_expense > total_income:
            alerts_triggered = True
            print(f"  [ALERT] Deficit Warning: Expenses ({total_expense:.2f}) exceed Income ({total_income:.2f}) by {total_expense - total_income:.2f}.")
        elif total_income > 0 and net_savings < 0.15 * total_income:
            alerts_triggered = True
            print(f"  [SUGGESTION] Low Savings Rate: Savings are under 15% of income. Consider trimming discretionary items.")

        if share_pct >= 40.0 and len(ranked_categories) > 1:
            alerts_triggered = True
            print(f"  [SUGGESTION] Concentration Risk: '{top_cat}' accounts for {share_pct:.1f}% of your monthly spending.")

        for cat, spent in ranked_categories:
            if cat in budgets and budgets[cat] > 0:
                limit = budgets[cat]
                ratio = spent / limit
                if ratio > 1.0:
                    alerts_triggered = True
                    print(f"  [OVER BUDGET] '{cat}' exceeded budget by {(spent - limit):.2f} ({spent:.2f}/{limit:.2f}).")
                elif ratio >= 0.85:
                    alerts_triggered = True
                    print(f"  [NEAR LIMIT] '{cat}' is at {ratio * 100:.1f}% of its monthly budget ({spent:.2f}/{limit:.2f}).")

        if not alerts_triggered:
            print("  [OK] Spending is well-balanced and within set budget limits.")
    else:
        print("\nNo expense entries recorded in this month.")


def view_all_transactions(records: list[dict]) -> None:
    """Display all recorded transactions."""
    if not records:
        print("\nNo transactions available.")
        return

    print("\n--- All Recorded Transactions ---")
    print(f"{'#':<4} {'Date':<12} {'Type':<8} {'Category':<15} {'Amount':>10}  Note")
    print("-" * 72)
    for idx, r in enumerate(records, start=1):
        print(
            f"{idx:<4} {r['date']:<12} {r['type'].capitalize():<8} "
            f"{r['category']:<15} {r['amount']:>10.2f}  {r['note']}"
        )


def main() -> None:
    records = load_transactions()
    budgets = load_budgets()

    menu_actions = {
        "1": ("Add Income", lambda: add_transaction(records, "income")),
        "2": ("Add Expense", lambda: add_transaction(records, "expense")),
        "3": ("Set Monthly Category Budget", lambda: set_monthly_budget(budgets, records)),
        "4": ("Generate Monthly Analysis & Alerts", lambda: generate_monthly_report(records, budgets)),
        "5": ("View All Transactions", lambda: view_all_transactions(records)),
    }

    while True:
        print("\n=== PERSONAL EXPENSE & BUDGET ANALYZER ===")
        for key, (label, _) in menu_actions.items():
            print(f"{key}. {label}")
        print("6. Exit")

        choice = input("Enter choice (1-6): ").strip()
        if choice in menu_actions:
            menu_actions[choice][1]()
        elif choice == "6":
            save_transactions(records)
            save_budgets(budgets)
            print("Data saved. Exiting program. Good luck with your evaluation!")
            break
        else:
            print("Invalid choice. Please enter a number between 1 and 6.")


if __name__ == "__main__":
    main()