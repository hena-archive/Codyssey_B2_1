from functools import wraps
from time import perf_counter
from typing import Callable, TypeVar, ParamSpec
import sys

P = ParamSpec("P")
R = TypeVar("R")


def measure_time(func: Callable[P, R]) -> Callable[P, R]:
    """함수 실행 시간을 측정해 표준 오류로 출력하는 데코레이터."""
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        started = perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = (perf_counter() - started) * 1000
            print(f"[실행 시간] {func.__name__}: {elapsed:.2f} ms", file=sys.stderr)
    return wrapper
