#!/usr/bin/env python3
"""Cleaner Planner desktop app (local-first)."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

DB_PATH = Path(__file__).with_name("cleaner_planner.db")
DATE_FMT = "%Y-%m-%d"
ALLOWED_FREQUENCIES_WEEKS = (4, 6, 8)


@dataclass
class Customer:
    id: int
    name: str
    address: str
    price: float
    frequency_weeks: int
    last_cleaned: str
    notes: str

    @property
    def next_clean(self) -> str:
        return compute_next_clean(self.last_cleaned, self.frequency_weeks)

    @property
    def days_until(self) -> int:
        return days_until(self.next_clean)


def parse_date(value: str) -> date:
    return datetime.strptime(value, DATE_FMT).date()


def today_str() -> str:
    return date.today().strftime(DATE_FMT)


def compute_next_clean(last_cleaned: str, frequency_weeks: int) -> str:
    last_date = parse_date(last_cleaned)
    next_date = last_date + timedelta(weeks=frequency_weeks)
    return next_date.strftime(DATE_FMT)


def days_until(date_str: str) -> int:
    return (parse_date(date_str) - date.today()).days


class CleanerPlannerDB:
    def __init__(self, path: Path = DB_PATH) -> None:
        self.path = path
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self._create_or_migrate_schema()

    def _create_or_migrate_schema(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                address TEXT NOT NULL,
                price REAL NOT NULL DEFAULT 0,
                frequency_weeks INTEGER NOT NULL CHECK(frequency_weeks IN (4, 6, 8)),
                last_cleaned TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT ''
            )
            """
        )

        columns = {
            row["name"] for row in self.conn.execute("PRAGMA table_info(customers)").fetchall()
        }

        if "price" not in columns:
            self.conn.execute("ALTER TABLE customers ADD COLUMN price REAL NOT NULL DEFAULT 0")
        if "notes" not in columns:
            self.conn.execute("ALTER TABLE customers ADD COLUMN notes TEXT NOT NULL DEFAULT ''")
        if "frequency_weeks" not in columns and "frequency_days" in columns:
            self.conn.execute("ALTER TABLE customers ADD COLUMN frequency_weeks INTEGER NOT NULL DEFAULT 4")
            self.conn.execute(
                """
                UPDATE customers
                SET frequency_weeks = CASE
                    WHEN frequency_days >= 56 THEN 8
                    WHEN frequency_days >= 42 THEN 6
                    ELSE 4
                END
                """
            )
        self.conn.commit()

    def add_customer(
        self,
        name: str,
        address: str,
        price: float,
        frequency_weeks: int,
        last_cleaned: str,
        notes: str,
    ) -> None:
        self.conn.execute(
            """
            INSERT INTO customers (name, address, price, frequency_weeks, last_cleaned, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name.strip(), address.strip(), price, frequency_weeks, last_cleaned, notes.strip()),
        )
        self.conn.commit()

    def update_customer(
        self,
        customer_id: int,
        name: str,
        address: str,
        price: float,
        frequency_weeks: int,
        last_cleaned: str,
        notes: str,
    ) -> None:
        self.conn.execute(
            """
            UPDATE customers
            SET name = ?, address = ?, price = ?, frequency_weeks = ?, last_cleaned = ?, notes = ?
            WHERE id = ?
            """,
            (name.strip(), address.strip(), price, frequency_weeks, last_cleaned, notes.strip(), customer_id),
        )
        self.conn.commit()

    def mark_cleaned_today(self, customer_id: int) -> None:
        self.conn.execute(
            "UPDATE customers SET last_cleaned = ? WHERE id = ?",
            (today_str(), customer_id),
        )
        self.conn.commit()

    def delete_customer(self, customer_id: int) -> None:
        self.conn.execute("DELETE FROM customers WHERE id = ?", (customer_id,))
        self.conn.commit()

    def fetch_customers(self) -> list[Customer]:
        rows = self.conn.execute(
            """
            SELECT id, name, address,
                   COALESCE(price, 0) AS price,
                   COALESCE(frequency_weeks, 4) AS frequency_weeks,
                   last_cleaned,
                   COALESCE(notes, '') AS notes
            FROM customers
            """
        ).fetchall()

        customers = [
            Customer(
                id=row["id"],
                name=row["name"],
                address=row["address"],
                price=float(row["price"]),
                frequency_weeks=int(row["frequency_weeks"]),
                last_cleaned=row["last_cleaned"],
                notes=row["notes"],
            )
            for row in rows
        ]
        return sorted(customers, key=lambda c: (c.days_until, c.name.lower()))


class CleanerPlannerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Cleaner Planner")
        self.root.geometry("1220x620")
        self.db = CleanerPlannerDB()

        self._build_ui()
        self.refresh_table()

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding=12)
        container.pack(fill=tk.BOTH, expand=True)

        form = ttk.LabelFrame(container, text="Customer Details", padding=10)
        form.pack(fill=tk.X)

        self.name_var = tk.StringVar()
        self.address_var = tk.StringVar()
        self.price_var = tk.StringVar(value="0")
        self.frequency_var = tk.StringVar(value="4")
        self.last_cleaned_var = tk.StringVar(value=today_str())
        self.notes_var = tk.StringVar()

        ttk.Label(form, text="Name").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        ttk.Entry(form, textvariable=self.name_var, width=24).grid(row=0, column=1, padx=4, pady=4)

        ttk.Label(form, text="Address").grid(row=0, column=2, sticky="w", padx=4, pady=4)
        ttk.Entry(form, textvariable=self.address_var, width=32).grid(row=0, column=3, padx=4, pady=4)

        ttk.Label(form, text="Price").grid(row=1, column=0, sticky="w", padx=4, pady=4)
        ttk.Entry(form, textvariable=self.price_var, width=12).grid(row=1, column=1, padx=4, pady=4, sticky="w")

        ttk.Label(form, text="Frequency (weeks)").grid(row=1, column=2, sticky="w", padx=4, pady=4)
        freq_combo = ttk.Combobox(
            form,
            textvariable=self.frequency_var,
            values=[str(v) for v in ALLOWED_FREQUENCIES_WEEKS],
            state="readonly",
            width=10,
        )
        freq_combo.grid(row=1, column=3, padx=4, pady=4, sticky="w")

        ttk.Label(form, text="Last cleaned (YYYY-MM-DD)").grid(row=2, column=0, sticky="w", padx=4, pady=4)
        ttk.Entry(form, textvariable=self.last_cleaned_var, width=20).grid(row=2, column=1, padx=4, pady=4, sticky="w")

        ttk.Label(form, text="Notes").grid(row=2, column=2, sticky="w", padx=4, pady=4)
        ttk.Entry(form, textvariable=self.notes_var, width=32).grid(row=2, column=3, padx=4, pady=4)

        actions = ttk.Frame(container, padding=(0, 10))
        actions.pack(fill=tk.X)

        ttk.Button(actions, text="Add Customer", command=self.add_customer).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions, text="Update Selected", command=self.update_selected).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions, text="Mark Cleaned Today", command=self.mark_cleaned).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions, text="Delete Selected", command=self.delete_selected).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions, text="Refresh", command=self.refresh_table).pack(side=tk.LEFT, padx=4)

        table_frame = ttk.LabelFrame(container, text="Schedule (Auto-Sorted: Most Urgent First)", padding=8)
        table_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("id", "name", "address", "price", "frequency", "last", "next", "due", "notes")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=16)

        headers = {
            "id": "ID",
            "name": "Name",
            "address": "Address",
            "price": "Price",
            "frequency": "Frequency (weeks)",
            "last": "Last Clean",
            "next": "Next Clean",
            "due": "Days Until",
            "notes": "Notes",
        }
        widths = {
            "id": 40,
            "name": 140,
            "address": 210,
            "price": 80,
            "frequency": 120,
            "last": 100,
            "next": 100,
            "due": 80,
            "notes": 280,
        }

        for col in columns:
            self.tree.heading(col, text=headers[col])
            self.tree.column(col, width=widths[col], anchor="w")

        y_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=y_scroll.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.bind("<<TreeviewSelect>>", self.populate_form_from_selection)

    def validate_inputs(self) -> tuple[str, str, float, int, str, str] | None:
        name = self.name_var.get().strip()
        address = self.address_var.get().strip()
        price_raw = self.price_var.get().strip()
        frequency_raw = self.frequency_var.get().strip()
        last_cleaned = self.last_cleaned_var.get().strip()
        notes = self.notes_var.get().strip()

        if not name:
            messagebox.showerror("Validation Error", "Name is required.")
            return None
        if not address:
            messagebox.showerror("Validation Error", "Address is required.")
            return None
        try:
            price = float(price_raw)
            if price < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Validation Error", "Price must be a number 0 or greater.")
            return None

        try:
            frequency_weeks = int(frequency_raw)
        except ValueError:
            messagebox.showerror("Validation Error", "Frequency must be a whole number.")
            return None

        if frequency_weeks not in ALLOWED_FREQUENCIES_WEEKS:
            messagebox.showerror("Validation Error", "Frequency must be 4, 6, or 8 weeks.")
            return None

        try:
            parse_date(last_cleaned)
        except ValueError:
            messagebox.showerror("Validation Error", "Last cleaned must be in YYYY-MM-DD format.")
            return None

        return name, address, price, frequency_weeks, last_cleaned, notes

    def selected_customer_id(self) -> int | None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a customer first.")
            return None
        return int(self.tree.item(selected[0], "values")[0])

    def add_customer(self) -> None:
        valid = self.validate_inputs()
        if not valid:
            return
        self.db.add_customer(*valid)
        self.refresh_table()
        self.clear_form()

    def update_selected(self) -> None:
        customer_id = self.selected_customer_id()
        if customer_id is None:
            return
        valid = self.validate_inputs()
        if not valid:
            return
        self.db.update_customer(customer_id, *valid)
        self.refresh_table()

    def mark_cleaned(self) -> None:
        customer_id = self.selected_customer_id()
        if customer_id is None:
            return
        self.db.mark_cleaned_today(customer_id)
        self.refresh_table()

    def delete_selected(self) -> None:
        customer_id = self.selected_customer_id()
        if customer_id is None:
            return
        if messagebox.askyesno("Delete Customer", "Are you sure you want to delete this customer?"):
            self.db.delete_customer(customer_id)
            self.refresh_table()
            self.clear_form()

    def refresh_table(self) -> None:
        for row in self.tree.get_children():
            self.tree.delete(row)

        for customer in self.db.fetch_customers():
            due_label = (
                "OVERDUE" if customer.days_until < 0 else "TODAY" if customer.days_until == 0 else str(customer.days_until)
            )
            self.tree.insert(
                "",
                tk.END,
                values=(
                    customer.id,
                    customer.name,
                    customer.address,
                    f"{customer.price:.2f}",
                    customer.frequency_weeks,
                    customer.last_cleaned,
                    customer.next_clean,
                    due_label,
                    customer.notes,
                ),
            )

    def populate_form_from_selection(self, _event: object) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        self.name_var.set(values[1])
        self.address_var.set(values[2])
        self.price_var.set(values[3])
        self.frequency_var.set(values[4])
        self.last_cleaned_var.set(values[5])
        self.notes_var.set(values[8])

    def clear_form(self) -> None:
        self.name_var.set("")
        self.address_var.set("")
        self.price_var.set("0")
        self.frequency_var.set("4")
        self.last_cleaned_var.set(today_str())
        self.notes_var.set("")


def main() -> None:
    root = tk.Tk()
    CleanerPlannerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
