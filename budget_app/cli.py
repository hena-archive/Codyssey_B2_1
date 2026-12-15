import argparse
from pathlib import Path
import sys

from budget_app.models import Transaction
from budget_app.repository import (
    BudgetRepository, CategoryRepository, TransactionRepository,
)
from budget_app.service import BudgetService, CategoryService, TransactionService
from budget_app.validators import validate_date

BASE_DIR = Path(__file__).resolve().parent.parent
# path 객체는 /로 붙일 수 있음.
DATA_DIR = BASE_DIR / "data"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="budget-app", description="JSONL 파일 기반 콘솔 가계부"
    )

    # 1. 하위 명령어들을 args.command에 담기
    # 2. 하위 명령어 없으면 에러 내기
    sub = parser.add_subparsers(dest="command", required=True)

    #                   사용자가 터미널에 입력하는 명령어 이름
    #                       최상위 명령어에 --help(-h)를 치면, 하위 명령어 목록 옆에 그 명령이 무슨 일을 하는지 한 줄 설명으로 나옵니다.
    # --- [ add ] ---
    add = sub.add_parser("add", help="거래 추가")

    # 여기 써 있는 애들만 들어갈 수 있다.
    # add.add_argument("type", choices=["income", "expense"])
    # # string을 int로 변환
    # add.add_argument("amount", type=int)
    # add.add_argument("category")
    # add.add_argument("description")
    # add.add_argument("date", help="YYYY-MM-DD")

    # --- [ list ] ---
    sub.add_parser("list", help="전체 거래 조회")

    # --- [ show ] ---
    show = sub.add_parser("show", help="거래 한 건 조회")
    show.add_argument("id", type=int)

    # --- [ update ] ---
    update = sub.add_parser("update", help="거래 수정")
    update.add_argument("id", type=int)
    update.add_argument("--type", choices=["income", "expense"])
    update.add_argument("--amount", type=int)
    update.add_argument("--category")
    update.add_argument("--description")
    update.add_argument("--date")

    # --- [ delete ] ---
    delete = sub.add_parser("delete", help="거래 삭제")
    delete.add_argument("id", type=int)

    # --- [ search ] ---
    search = sub.add_parser("search", help="거래 검색")
    search.add_argument("--type", choices=["income", "expense"])
    search.add_argument("--category")
    search.add_argument("--month", help="YYYY-MM")
    search.add_argument("--keyword")

    # --- [ summary ] ---
    summary = sub.add_parser("summary", help="월별 통계")
    summary.add_argument("month", help="YYYY-MM")

    # --- [ category ] ---
    category = sub.add_parser("category", help="카테고리 관리")
    category_sub = category.add_subparsers(dest="category_action", required=True)
    category_add = category_sub.add_parser("add")
    category_add.add_argument("type", choices=["income", "expense"])
    category_add.add_argument("name")
    category_sub.add_parser("list")
    category_delete = category_sub.add_parser("delete")
    category_delete.add_argument("id", type=int)

    # --- [ budget ] ---
    budget = sub.add_parser("budget", help="예산 관리")
    budget_sub = budget.add_subparsers(dest="budget_action", required=True)
    budget_set = budget_sub.add_parser("set")
    budget_set.add_argument("month", help="YYYY-MM")
    budget_set.add_argument("category")
    budget_set.add_argument("amount", type=int)
    budget_sub.add_parser("list")

    # --- [ export ] ---
    export = sub.add_parser("export", help="거래 내역 CSV 내보내기")
    export.add_argument("path", type=Path)

    # --- [ import ] ---
    import_cmd = sub.add_parser("import", help="CSV 거래 내역 가져오기")
    import_cmd.add_argument("path", type=Path)

    return parser


def format_transaction(item: Transaction) -> str:
    kind = "수입" if item.type == "income" else "지출"
    return (
        f"#{item.id} | {item.date} | {kind} | {item.amount:,}원 | "
        f"{item.category} | {item.description}"
    )

def prompt_add_transaction(service):
    # date = input("날짜(YYYY-MM-DD): ").strip()

    while True:
        date = input("날짜(YYYY-MM-DD): ").strip()

        try:
            validate_date(date)
            break
        except ValueError as e:
            print(f"오류: {e}")


    transaction_type = input("타입(income/expense): ").strip()
    category = input("카테고리: ").strip()
    amount = input("금액(양수): ").strip()
    memo = input("메모(선택): ").strip()

    tags_input = input(
        "태그(쉼표로 구분, 없으면 엔터): "
    ).strip()

    tags = [
        tag.strip()
        for tag in tags_input.split(",")
        if tag.strip()
    ]

    transaction = service.add_transaction(
        date=date,
        transaction_type=transaction_type,
        category=category,
        amount=int(amount),
        memo=memo,
        tags=tags,
    )

    print(f"[저장 완료] id={transaction.id}")

    return transaction

def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    # 그냥 출력
    # print("#" * 100)
    # print(type(args))
    # print(args)
    # print("#" * 100)
    # print()

    # dict로 꺼내게 가능
    # print("#" * 100)
    # print(vars(args))
    # print("#" * 100)

    try:
        transaction_repo = TransactionRepository(DATA_DIR / "transactions.jsonl")
        category_repo = CategoryRepository(DATA_DIR / "categories.jsonl")
        budget_repo = BudgetRepository(DATA_DIR / "budgets.jsonl")

        transactions = TransactionService(transaction_repo)
        categories = CategoryService(category_repo, transaction_repo, budget_repo)
        budgets = BudgetService(budget_repo, category_repo)

        if args.command == "add":
            # item = transactions.add_transaction(
            #     args.type, args.amount, args.category, args.description, args.date
            # )

            item = prompt_add_transaction(transactions)
            print("거래를 추가했습니다:", format_transaction(item))

        elif args.command == "list":
            items = list(transactions.get_all_transactions())
            if not items:
                print("등록된 거래가 없습니다.")
            for item in items:
                print(format_transaction(item))

        elif args.command == "show":
            print(format_transaction(transactions.get_transaction(args.id)))

        elif args.command == "update":
            old = transactions.get_transaction(args.id)
            updated = Transaction(
                id=old.id,
                type=args.type or old.type,
                amount=args.amount if args.amount is not None else old.amount,
                category=args.category if args.category is not None else old.category,
                description=args.description if args.description is not None else old.description,
                date=args.date if args.date is not None else old.date,
            )
            transactions.update_transaction(updated)
            print("거래를 수정했습니다:", format_transaction(updated))

        elif args.command == "delete":
            transactions.delete_transaction(args.id)
            print(f"ID {args.id} 거래를 삭제했습니다.")

        elif args.command == "search":
            found = list(transactions.search_transactions(
                args.type, args.category, args.month, args.keyword
            ))
            if not found:
                print("검색 결과가 없습니다.")
            for item in found:
                print(format_transaction(item))

        elif args.command == "summary":
            result = transactions.get_monthly_summary(args.month)
            print(f"=== {result['month']} 월별 통계 ===")
            print(f"수입: {result['income']:,}원")
            print(f"지출: {result['expense']:,}원")
            print(f"잔액: {result['balance']:,}원")
            print(f"거래 건수: {result['transaction_count']}건")
            print("카테고리별 지출:")
            for name, amount in result["category_expenses"].items():
                print(f"  {name}: {amount:,}원")

        elif args.command == "category":
            if args.category_action == "add":
                item = categories.add(args.name, args.type)
                print(f"카테고리를 추가했습니다: #{item.id} {item.name} ({item.type})")
            elif args.category_action == "list":
                items = list(categories.get_all())
                if not items:
                    print("등록된 카테고리가 없습니다.")
                for item in items:
                    print(f"#{item.id} | {item.type} | {item.name}")
            elif args.category_action == "delete":
                categories.delete(args.id)
                print(f"카테고리 #{args.id}를 삭제했습니다.")

        elif args.command == "budget":
            if args.budget_action == "set":
                item = budgets.set_budget(args.month, args.category, args.amount)
                print(f"예산을 설정했습니다: {item.month} | {item.category} | {item.amount:,}원")
            elif args.budget_action == "list":
                items = list(budgets.get_all())
                if not items:
                    print("등록된 예산이 없습니다.")
                for item in items:
                    print(f"#{item.id} | {item.month} | {item.category} | {item.amount:,}원")

        elif args.command == "export":
            count = transactions.export_csv(args.path)
            print(f"{count}건을 CSV로 내보냈습니다: {args.path}")

        elif args.command == "import":
            count = transactions.import_csv(args.path)
            print(f"{count}건을 가져왔습니다.")

        return 0

    except (ValueError, OSError) as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 1

# python -m budget_app.cli로 실행할 때
if __name__ == "__main__":
    raise SystemExit(main())
