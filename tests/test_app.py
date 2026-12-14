import tempfile
import unittest
from pathlib import Path

from budget_app.models import Transaction
from budget_app.repository import (
    BudgetRepository, CategoryRepository, TransactionRepository,
)
from budget_app.service import BudgetService, CategoryService, TransactionService


class BudgetAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        base = Path(self.temp_dir.name)
        self.tx_repo = TransactionRepository(base / "transactions.jsonl")
        self.cat_repo = CategoryRepository(base / "categories.jsonl")
        self.budget_repo = BudgetRepository(base / "budgets.jsonl")
        self.tx = TransactionService(self.tx_repo)
        self.categories = CategoryService(self.cat_repo, self.tx_repo, self.budget_repo)
        self.budgets = BudgetService(self.budget_repo, self.cat_repo)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_crud_and_summary(self):
        self.tx.add_transaction("income", 100000, "급여", "월급", "2026-12-01")
        self.tx.add_transaction("expense", 10000, "식비", "점심", "2026-12-02")
        self.assertEqual(self.tx.get_transaction(1).amount, 100000)
        updated = Transaction(2, "expense", 12000, "식비", "저녁", "2026-12-02")
        self.tx.update_transaction(updated)
        summary = self.tx.get_monthly_summary("2026-12")
        self.assertEqual(summary["income"], 100000)
        self.assertEqual(summary["expense"], 12000)
        self.tx.delete_transaction(1)
        self.assertEqual(len(list(self.tx.get_all_transactions())), 1)

    def test_category_and_budget(self):
        self.categories.add("식비", "expense")
        self.budgets.set_budget("2026-12", "식비", 200000)
        self.tx.add_transaction("expense", 50000, "식비", "점심", "2026-12-02")
        status = self.budgets.get_monthly_status("2026-12", self.tx_repo)
        self.assertEqual(status[0]["remaining"], 150000)

    def test_invalid_transaction(self):
        with self.assertRaises(ValueError):
            self.tx.add_transaction("expense", -1, "식비", "점심", "2026-12-02")


if __name__ == "__main__":
    unittest.main()
