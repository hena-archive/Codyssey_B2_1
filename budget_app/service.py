import csv
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path

from budget_app.decorators import measure_time
from budget_app.models import Budget, Category, Transaction, TransactionType
from budget_app.repository import (
    BudgetRepository, CategoryRepository, TransactionRepository,
)
from budget_app.validators import (
    validate_budget, validate_category, validate_month, validate_transaction,
)


class TransactionService:
    def __init__(self, repository: TransactionRepository) -> None:
        self.repository = repository

    def get_all_transactions(self) -> Iterator[Transaction]:
        return self.repository.get_all()

    def get_transaction(self, transaction_id: int) -> Transaction:
        transaction = self.repository.get_by_id(transaction_id)
        if transaction is None:
            raise ValueError(f"ID {transaction_id}인 거래를 찾을 수 없습니다.")
        return transaction

    def _next_id(self) -> int:
        return max((item.id for item in self.repository.get_all()), default=0) + 1

    def add_transaction(
        self, 
        transaction_type: TransactionType, 
        amount: int,
        category: str, 
        description: str, 
        date: str,
        memo: str = "",
        tags: list[str] | None = None,
    ) -> Transaction:
        transaction = Transaction(
            self._next_id(), transaction_type, amount, category.strip(),
            description.strip(), date,
        )
        validate_transaction(transaction)
        self.repository.add(transaction)
        return transaction

    def update_transaction(self, transaction: Transaction) -> None:
        validate_transaction(transaction)
        if not self.repository.update(transaction):
            raise ValueError(f"ID {transaction.id}인 거래를 찾을 수 없습니다.")

    def delete_transaction(self, transaction_id: int) -> None:
        if transaction_id <= 0:
            raise ValueError("거래 ID는 1 이상이어야 합니다.")
        if not self.repository.delete(transaction_id):
            raise ValueError(f"ID {transaction_id}인 거래를 찾을 수 없습니다.")

    def search_transactions(
        self, transaction_type: TransactionType | None = None,
        category: str | None = None, month: str | None = None,
        keyword: str | None = None,
    ) -> Iterator[Transaction]:
        if transaction_type is not None and transaction_type not in ("income", "expense"):
            raise ValueError("거래 유형은 income 또는 expense만 가능합니다.")
        if month is not None:
            validate_month(month)
        for transaction in self.repository.get_all():
            if transaction_type is not None and transaction.type != transaction_type:
                continue
            if category is not None and transaction.category != category:
                continue
            if month is not None and not transaction.date.startswith(month):
                continue
            if keyword is not None and keyword.casefold() not in transaction.description.casefold():
                continue
            yield transaction

    @measure_time
    def get_monthly_summary(self, month: str) -> dict:
        validate_month(month)
        income = 0
        expense = 0
        count = 0
        category_expenses: dict[str, int] = defaultdict(int)
        for transaction in self.search_transactions(month=month):
            count += 1
            if transaction.type == "income":
                income += transaction.amount
            else:
                expense += transaction.amount
                category_expenses[transaction.category] += transaction.amount
        return {
            "month": month, "income": income, "expense": expense,
            "balance": income - expense, "transaction_count": count,
            "category_expenses": dict(category_expenses),
        }

    def export_csv(self, destination: Path) -> int:
        fields = ["id", "type", "amount", "category", "description", "date"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        count = 0
        with destination.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            for transaction in self.repository.get_all():
                writer.writerow({
                    "id": transaction.id, "type": transaction.type,
                    "amount": transaction.amount, "category": transaction.category,
                    "description": transaction.description, "date": transaction.date,
                })
                count += 1
        return count

    def import_csv(self, source: Path) -> int:
        imported = 0
        with source.open("r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            required = {"type", "amount", "category", "description", "date"}
            if reader.fieldnames is None or not required.issubset(reader.fieldnames):
                raise ValueError("CSV에는 type, amount, category, description, date 열이 필요합니다.")
            for row in reader:
                try:
                    transaction = Transaction(
                        id=self._next_id(),
                        type=row["type"].strip(),  # type: ignore[arg-type]
                        amount=int(row["amount"]),
                        category=row["category"].strip(),
                        description=row["description"].strip(),
                        date=row["date"].strip(),
                    )
                    validate_transaction(transaction)
                    self.repository.add(transaction)
                    imported += 1
                except (ValueError, TypeError) as exc:
                    raise ValueError(f"CSV {reader.line_num}번째 줄을 가져오지 못했습니다: {exc}") from exc
        return imported


class CategoryService:
    def __init__(self, repository: CategoryRepository, transactions: TransactionRepository,
                 budgets: BudgetRepository) -> None:
        self.repository = repository
        self.transactions = transactions
        self.budgets = budgets

    def get_all(self) -> Iterator[Category]:
        return self.repository.get_all()

    def add(self, name: str, category_type: TransactionType) -> Category:
        category = Category(
            id=max((item.id for item in self.repository.get_all()), default=0) + 1,
            name=name.strip(), type=category_type,
        )
        validate_category(category)
        if any(item.name.casefold() == category.name.casefold() and item.type == category.type
               for item in self.repository.get_all()):
            raise ValueError("같은 유형에 동일한 카테고리가 이미 존재합니다.")
        self.repository.add(category)
        return category

    def delete(self, category_id: int) -> None:
        category = self.repository.get_by_id(category_id)
        if category is None:
            raise ValueError(f"ID {category_id}인 카테고리를 찾을 수 없습니다.")
        if any(item.category == category.name for item in self.transactions.get_all()):
            raise ValueError("거래 내역에서 사용 중인 카테고리는 삭제할 수 없습니다.")
        if any(item.category == category.name for item in self.budgets.get_all()):
            raise ValueError("예산에서 사용 중인 카테고리는 삭제할 수 없습니다.")
        self.repository.delete(category_id)


class BudgetService:
    def __init__(self, repository: BudgetRepository, categories: CategoryRepository) -> None:
        self.repository = repository
        self.categories = categories

    def get_all(self) -> Iterator[Budget]:
        return self.repository.get_all()

    def set_budget(self, month: str, category: str, amount: int) -> Budget:
        validate_month(month)
        if not any(item.name == category and item.type == "expense"
                   for item in self.categories.get_all()):
            raise ValueError("등록된 지출 카테고리만 예산을 설정할 수 있습니다.")
        existing = next((item for item in self.repository.get_all()
                         if item.month == month and item.category == category), None)
        if existing:
            updated = Budget(existing.id, month, category, amount)
            validate_budget(updated)
            self.repository.update(updated)
            return updated
        budget = Budget(
            max((item.id for item in self.repository.get_all()), default=0) + 1,
            month, category, amount,
        )
        validate_budget(budget)
        self.repository.add(budget)
        return budget

    def get_monthly_status(self, month: str, transactions: TransactionRepository) -> list[dict]:
        validate_month(month)
        spent: dict[str, int] = defaultdict(int)
        for transaction in transactions.get_all():
            if transaction.type == "expense" and transaction.date.startswith(month):
                spent[transaction.category] += transaction.amount
        result = []
        for budget in self.repository.get_all():
            if budget.month == month:
                used = spent[budget.category]
                result.append({
                    "category": budget.category, "budget": budget.amount,
                    "spent": used, "remaining": budget.amount - used,
                })
        return result
