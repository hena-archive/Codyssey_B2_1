import json
import os
import tempfile
from pathlib import Path
from collections.abc import Callable, Iterator
from typing import TypeVar

from budget_app.models import Budget, Category, Transaction

T = TypeVar("T")


class JsonlRepository:
    """JSONL 파일 하나를 다루는 공통 저장소."""

    def __init__(
        self,
        file_path: Path,
        from_dict: Callable[[dict], T],
        to_dict: Callable[[T], dict],
    ) -> None:
        self.file_path = file_path
        self.from_dict = from_dict
        self.to_dict = to_dict
        # parents: 중간 경로 폴더가 없어도 한꺼번에 다 만들어 줍니다.
        # exist_ok=True: 폴더가 이미 존재해도 에러
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # exist_ok=True: 파일이 이미 있다면 기존 데이터를 절대 지우지 않고 그대로 둡니다
        self.file_path.touch(exist_ok=True)

    def get_all(self) -> Iterator[T]:
        with self.file_path.open("r", encoding="utf-8-sig") as file:
            print("get_all\n")
            for line_number, line in enumerate(file, start=1):
                if not line.strip():
                    continue
                try:
                    yield self.from_dict(json.loads(line))
                except (json.JSONDecodeError, TypeError, KeyError, ValueError) as exc:
                    raise ValueError(
                        f"{self.file_path.name}의 {line_number}번째 줄 데이터가 올바르지 않습니다: {exc}"
                    ) from exc

    def get_by_id(self, item_id: int) -> T | None:
        for item in self.get_all():
            if getattr(item, "id") == item_id:
                return item
        return None

    def add(self, item: T) -> None:
        with self.file_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(self.to_dict(item), ensure_ascii=False) + "\n")

    def _rewrite(self, items: Iterator[T]) -> None:
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=self.file_path.parent,
                prefix=f".{self.file_path.name}.", suffix=".tmp", delete=False
            ) as temp_file:
                temp_path = Path(temp_file.name)
                for item in items:
                    temp_file.write(json.dumps(self.to_dict(item), ensure_ascii=False) + "\n")
                temp_file.flush()
                os.fsync(temp_file.fileno())
            os.replace(temp_path, self.file_path)
        except Exception:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
            raise

    def update(self, updated_item: T) -> bool:
        item_id = getattr(updated_item, "id")
        found = False

        def updated_items() -> Iterator[T]:
            nonlocal found
            for item in self.get_all():
                if getattr(item, "id") == item_id:
                    if found:
                        raise ValueError(f"중복 ID {item_id}가 저장되어 있습니다.")
                    found = True
                    yield updated_item
                else:
                    yield item

        self._rewrite(updated_items())
        return found

    def delete(self, item_id: int) -> bool:
        found = False

        def remaining_items() -> Iterator[T]:
            nonlocal found
            for item in self.get_all():
                if getattr(item, "id") == item_id:
                    found = True
                    continue
                yield item

        self._rewrite(remaining_items())
        return found


def transaction_from_dict(data: dict) -> Transaction:
    return Transaction(**data)


def category_from_dict(data: dict) -> Category:
    return Category(**data)


def budget_from_dict(data: dict) -> Budget:
    return Budget(**data)


def transaction_to_dict(item: Transaction) -> dict:
    return {
        "id": item.id, "type": item.type, "amount": item.amount,
        "category": item.category, "description": item.description, "date": item.date,
    }


def category_to_dict(item: Category) -> dict:
    return {"id": item.id, "name": item.name, "type": item.type}


def budget_to_dict(item: Budget) -> dict:
    return {"id": item.id, "month": item.month, "category": item.category, "amount": item.amount}

# 상속이었음...
class TransactionRepository(JsonlRepository):
    def __init__(self, file_path: Path) -> None:
        super().__init__(file_path, transaction_from_dict, transaction_to_dict)


class CategoryRepository(JsonlRepository):
    def __init__(self, file_path: Path) -> None:
        super().__init__(file_path, category_from_dict, category_to_dict)


class BudgetRepository(JsonlRepository):
    def __init__(self, file_path: Path) -> None:
        super().__init__(file_path, budget_from_dict, budget_to_dict)
