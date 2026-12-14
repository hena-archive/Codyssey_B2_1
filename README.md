# Python 콘솔 가계부

Python 표준 라이브러리만 사용하는 JSONL 기반 콘솔 가계부입니다. Python 3.10 이상이 필요합니다.

## 실행

프로젝트 최상위 디렉터리에서 실행합니다.

```bash
python -m budget_app --help
```

## 주요 명령어

```bash
# 거래 추가
python -m budget_app add expense 15000 식비 "점심 식사" 2026-12-12
python -m budget_app add income 3000000 급여 "12월 월급" 2026-12-01

# 거래 조회
python -m budget_app list
python -m budget_app show 1

# 거래 수정 및 삭제
python -m budget_app update 1 --amount 20000 --description "저녁 식사"
python -m budget_app delete 1

# 검색 및 월별 통계
python -m budget_app search --type expense --month 2026-12
python -m budget_app search --category 식비 --keyword 점심
python -m budget_app summary 2026-12

# 카테고리
python -m budget_app category add expense 식비
python -m budget_app category add income 급여
python -m budget_app category list
python -m budget_app category delete 1

# 예산 (지출 카테고리 등록 후 설정)
python -m budget_app budget set 2026-12 식비 300000
python -m budget_app budget list

# CSV
python -m budget_app export backup.csv
python -m budget_app import backup.csv
```

## 데이터 저장

`data/` 디렉터리에 다음 JSONL 파일을 사용합니다.

- `transactions.jsonl`: 거래 내역
- `categories.jsonl`: 카테고리
- `budgets.jsonl`: 월별 카테고리 예산

각 줄은 독립적인 JSON 객체입니다. 수정 및 삭제는 같은 디렉터리에 임시 파일을 작성한 뒤 `os.replace()`로 교체합니다.

## 설계

- CLI: `argparse`로 명령어와 인자를 처리합니다.
- Service: 입력 검증과 가계부 규칙을 처리합니다.
- Repository: JSONL 파일 입출력을 담당합니다.
- Models: `dataclass`로 데이터 구조를 정의합니다.
- Generator: `get_all()`과 검색 메서드는 `yield`를 사용해 데이터를 순차적으로 제공합니다.
- Decorator: 월별 통계 메서드에 `@measure_time`을 적용해 실행 시간을 측정합니다.
- CSV: 표준 라이브러리 `csv`로 가져오기와 내보내기를 지원합니다.

CSV 가져오기는 기존 ID와 충돌하지 않도록 새 ID를 부여합니다. 가져오기 도중 오류가 발생하면 오류가 발생한 행을 안내합니다. 단, CSV 가져오기는 행 단위 저장이므로 오류 이전에 가져온 행은 저장되어 있을 수 있습니다.

## 주의사항

이 프로젝트는 로컬 단일 사용자 학습용입니다. 여러 프로세스의 동시 쓰기, 암호화, 백업 자동화, 데이터베이스 수준의 트랜잭션은 제공하지 않습니다.
