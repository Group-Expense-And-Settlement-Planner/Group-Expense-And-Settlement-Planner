import csv
import os

MEMBERS_FILE = "members.csv"
EXPENSES_FILE = "expenses.csv"
PAYMENTS_FILE = "payments.csv"
CATEGORIES = ["Food", "Travel", "Stay", "Other"]
W = 42   
members = []    
expenses = []   
payments = []   



def ok(msg):
    print(f"  ✔ {msg}")


def err(msg):
    print(f"  ✘ {msg}")


def banner():
    print("╔" + "═" * (W - 2) + "╗")
    print("║" + "GROUP EXPENSE SPLITTER & TRACKER".center(W - 2) + "║")
    print("╚" + "═" * (W - 2) + "╝")


def show_menu():
    items = ["Add member", "Record expense", "View expenses",
             "Delete expense", "Record payment", "Show report",
             "Export report.txt", "Save & exit"]
    print()
    print("┌" + "─" * (W - 2) + "┐")
    for i, item in enumerate(items, 1):
        print("│  " + f"[{i}] {item}".ljust(W - 4) + "│")
    print("└" + "─" * (W - 2) + "┘")


# ---------- Storage (CSV files) ----------
def read_rows(filename):
    rows = []
    if os.path.exists(filename):
        with open(filename, newline="") as f:
            reader = csv.reader(f)
            next(reader, None)              
            for row in reader:
                if row:
                    rows.append(row)
    return rows


def load_data():
    for row in read_rows(MEMBERS_FILE):
        members.append(row[0])
    for row in read_rows(EXPENSES_FILE):
        expenses.append([row[0], float(row[1]), row[2], row[3], row[4].split("|")])
    for row in read_rows(PAYMENTS_FILE):
        payments.append([row[0], row[1], float(row[2])])


def save_data():
    with open(MEMBERS_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["name"])
        for m in members:
            writer.writerow([m])
    with open(EXPENSES_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["description", "amount", "category", "payer", "participants"])
        for desc, amount, cat, payer, parts in expenses:
            writer.writerow([desc, amount, cat, payer, "|".join(parts)])
    with open(PAYMENTS_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["from", "to", "amount"])
        for p in payments:
            writer.writerow(p)


# ---------- Input helpers ----------
def ask_amount(prompt):
    while True:
        text = input(prompt).strip()
        if text.replace(".", "", 1).isdigit():
            amount = float(text)
            if amount > 0:
                return round(amount, 2)
            err("Must be positive.")
        else:
            err("Enter a valid number.")


def ask_member(prompt):
    name = input(prompt).strip().title()
    while name not in members:
        err("Unknown member.")
        name = input(prompt).strip().title()
    return name


def ask_category():
    for i, c in enumerate(CATEGORIES, 1):
        print(f"    {i}. {c}")
    while True:
        text = input("  Category number > ").strip()
        if text.isdigit() and 1 <= int(text) <= len(CATEGORIES):
            return CATEGORIES[int(text) - 1]
        err("Choose a number from the list.")


# ---------- Members, expenses, payments ----------
def add_member():
    name = input("  Name > ").strip().title()
    if name == "" or name in members:
        err("Empty or duplicate name.")
    else:
        members.append(name)
        ok(f"{name} added.")


def record_expense():
    if len(members) < 2:
        err("Add at least 2 members first.")
        return
    print("  Members:", ", ".join(members))
    desc = input("  Description > ").strip()
    amount = ask_amount("  Amount (Rs) > ")
    category = ask_category()
    payer = ask_member("  Paid by > ")
    parts = []
    while not parts:
        text = input("  Split between (names or 'all') > ")
        if text.strip().lower() == "all":
            parts = members[:]
        else:
            parts = [n.strip().title() for n in text.split(",")]
            if any(n not in members for n in parts):
                err("Unknown name in list.")
                parts = []
    expenses.append([desc, amount, category, payer, parts])
    ok(f"Recorded: {desc}, Rs {amount:.2f} ({category})")


def view_expenses():
    print()
    if len(expenses) == 0:
        err("No expenses yet.")
        return
    print(f"{'#':<3}{'Description':<13}{'Amount':>9}  {'Category':<8}{'Payer':<8}")
    print("─" * W)
    for i, (desc, amount, cat, payer, parts) in enumerate(expenses, 1):
        print(f"{i:<3}{desc[:12]:<13}{amount:>9.2f}  {cat[:7]:<8}{payer[:8]:<8}")
        print(f"   split: {', '.join(parts)}")
    print("─" * W)


def delete_expense():
    if len(expenses) == 0:
        err("No expenses to delete.")
        return
    view_expenses()
    text = input("  Expense number to delete > ").strip()
    if text.isdigit() and 1 <= int(text) <= len(expenses):
        removed = expenses.pop(int(text) - 1)
        ok(f"Deleted: {removed[0]}")
    else:
        err("Invalid number.")


def record_payment():
    if len(members) < 2:
        err("Add at least 2 members first.")
        return
    print("  Members:", ", ".join(members))
    sender = ask_member("  Who paid? > ")
    receiver = ask_member("  Paid to? > ")
    if sender == receiver:
        err("A person cannot pay themselves.")
        return
    amount = ask_amount("  Amount (Rs) > ")
    payments.append([sender, receiver, amount])
    ok(f"Payment recorded: {sender} paid {receiver} Rs {amount:.2f}")


# ---------- Balances ----------
def compute_balances():
    balance = {m: 0.0 for m in members}
    for desc, amount, cat, payer, parts in expenses:
        balance[payer] += amount            # payer is credited the full amount
        share = amount / len(parts)         # equal share for each participant
        for person in parts:
            balance[person] -= share        # each participant is debited
    for sender, receiver, amount in payments:
        balance[sender] += amount           # paying a debt raises your balance
        balance[receiver] -= amount         # receiving lowers what you are owed
    return {m: round(b, 2) for m, b in balance.items()}


# ---------- Settlement (greedy) ----------
def settle(balance):
    plan = []
    debtors = [[m, -b] for m, b in balance.items() if b < 0]
    creditors = [[m, b] for m, b in balance.items() if b > 0]
    while debtors and creditors:
        debtors.sort(key=lambda x: x[1], reverse=True)
        creditors.sort(key=lambda x: x[1], reverse=True)
        d, c = debtors[0], creditors[0]     # largest debtor and creditor
        pay = round(min(d[1], c[1]), 2)
        plan.append((d[0], c[0], pay))
        d[1] = round(d[1] - pay, 2)
        c[1] = round(c[1] - pay, 2)
        if d[1] == 0:
            debtors.pop(0)
        if c[1] == 0:
            creditors.pop(0)
    return plan


# ---------- Report ----------
def build_report():
    balance = compute_balances()
    paid = {m: 0.0 for m in members}
    owed = {m: 0.0 for m in members}
    by_category = {c: 0.0 for c in CATEGORIES}
    total = 0.0
    for desc, amount, cat, payer, parts in expenses:
        total += amount
        by_category[cat] += amount
        paid[payer] += amount
        for person in parts:
            owed[person] += amount / len(parts)
    out = ["",
           "EXPENSE REPORT",
           f"Total spend : Rs {total:,.2f}",
           f"Expenses    : {len(expenses)}",
           f"Payments    : {len(payments)}",
           "",
           "SPENDING BY CATEGORY"]
    for c in CATEGORIES:
        out.append(f"  {c:<10}Rs {by_category[c]:>9,.2f}")
    out += ["",
            f"{'Member':<12}{'Paid':>10}{'Owed':>10}{'Net now':>10}",
            "─" * W]
    for m in members:
        out.append(f"{m[:11]:<12}{paid[m]:>10.2f}{owed[m]:>10.2f}{balance[m]:>10.2f}")
    out += ["─" * W, "Net now includes payments already made.", ""]
    if len(payments) > 0:
        out.append("PAYMENTS MADE")
        for sender, receiver, amount in payments:
            out.append(f"  {sender} ──▶ {receiver}   Rs {amount:.2f}")
        out.append("")
    out.append("STILL TO SETTLE")
    plan = settle(balance)
    for i, (d, c, amt) in enumerate(plan, 1):
        out.append(f"  {i}. {d} ──▶ {c}   Rs {amt:.2f}")
    if len(plan) == 0:
        out.append("  All settled!")
    return "\n".join(out)


def export_report():
    with open("report.txt", "w", encoding="utf-8") as f:
        f.write(build_report())
    ok("Saved report.txt")


# ---------- Main menu ----------
load_data()
banner()
while True:
    show_menu()
    choice = input("  Choose > ").strip()
    if choice == "1":
        add_member()
    elif choice == "2":
        record_expense()
    elif choice == "3":
        view_expenses()
    elif choice == "4":
        delete_expense()
    elif choice == "5":
        record_payment()
    elif choice == "6":
        print(build_report())
    elif choice == "7":
        export_report()
    elif choice == "8":
        save_data()
        ok("Data saved. Goodbye!")
        break
    else:
        err("Invalid choice.")