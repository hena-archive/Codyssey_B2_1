from datetime import datetime

from budget_app.models import Budget, Category, Transaction

def validate_date(value: str) -> None:
    if not isinstance(value, str):
        raise ValueError("날짜는 문자열이어야 합니다.")

    try:
        parsed_date = datetime.strptime(value, "%Y-%m-%d")

        # 입력 형식까지 정확하게 일치하는지 확인
        if parsed_date.strftime("%Y-%m-%d") != value:
            raise ValueError
        # if parsed_date.isoformat() != value:
        #     raise ValueError

    except ValueError:
        raise ValueError(
            f"올바르지 않은 날짜입니다: {value} "
            "(YYYY-MM-DD 형식으로 입력하세요.)"
        )


def validate_month(month: str) -> None:
    try:
        datetime.strptime(month, "%Y-%m")
    except (TypeError, ValueError):
        raise ValueError("월은 YYYY-MM 형식의 올바른 값이어야 합니다.") from None


def validate_transaction(transaction: Transaction) -> None:
    if isinstance(transaction.id, bool) or not isinstance(transaction.id, int) or transaction.id <= 0:
        raise ValueError("거래 ID는 1 이상의 정수여야 합니다.")
    if transaction.type not in ("income", "expense"):
        raise ValueError("거래 유형은 income 또는 expense만 가능합니다.")
    if isinstance(transaction.amount, bool) or not isinstance(transaction.amount, int) or transaction.amount <= 0:
        raise ValueError("금액은 1 이상의 정수여야 합니다.")
    if not isinstance(transaction.category, str) or not transaction.category.strip():
        raise ValueError("카테고리를 입력해야 합니다.")
    if not isinstance(transaction.description, str) or not transaction.description.strip():
        raise ValueError("설명을 입력해야 합니다.")
    if not isinstance(transaction.date, str):
        raise ValueError("날짜는 YYYY-MM-DD 형식이어야 합니다.")
    try:
        validate_date(transaction.date)
        datetime.strptime(transaction.date, "%Y-%m-%d")
    except ValueError:
        raise ValueError("날짜는 YYYY-MM-DD 형식의 올바른 날짜여야 합니다.") from None


def validate_category(category: Category) -> None:
    if isinstance(category.id, bool) or not isinstance(category.id, int) or category.id <= 0:
        raise ValueError("카테고리 ID는 1 이상의 정수여야 합니다.")
    if category.type not in ("income", "expense"):
        raise ValueError("카테고리 유형은 income 또는 expense만 가능합니다.")
    if not category.name.strip():
        raise ValueError("카테고리 이름을 입력해야 합니다.")


def validate_budget(budget: Budget) -> None:
    if isinstance(budget.id, bool) or not isinstance(budget.id, int) or budget.id <= 0:
        raise ValueError("예산 ID는 1 이상의 정수여야 합니다.")
    validate_month(budget.month)
    if not budget.category.strip():
        raise ValueError("카테고리를 입력해야 합니다.")
    if isinstance(budget.amount, bool) or not isinstance(budget.amount, int) or budget.amount <= 0:
        raise ValueError("예산 금액은 1 이상의 정수여야 합니다.")
