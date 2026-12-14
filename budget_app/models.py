from dataclasses import dataclass
from typing import Literal

TransactionType = Literal["income", "expense"]


@dataclass
class Transaction:
    id: int
    type: TransactionType
    amount: int
    category: str
    description: str
    date: str


@dataclass
class Category:
    id: int
    name: str
    type: TransactionType


@dataclass
class Budget:
    id: int
    month: str
    category: str
    amount: int
