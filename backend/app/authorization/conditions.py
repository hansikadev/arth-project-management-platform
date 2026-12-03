"""Registry of named, reusable policy conditions.

A condition is a predicate over a PolicyContext. Each carries the human-readable
message returned to the client when it is the reason an action is denied.
"""
from collections.abc import Callable
from dataclasses import dataclass

from app.authorization.context import PolicyContext


@dataclass(frozen=True)
class Condition:
    name: str
    check: Callable[[PolicyContext], bool]
    message: str | Callable[[PolicyContext], str]

    def failure_message(self, ctx: PolicyContext) -> str:
        return self.message(ctx) if callable(self.message) else self.message


CONDITIONS: dict[str, Condition] = {}


def condition(name: str, message: str | Callable[[PolicyContext], str]):
    def register(fn: Callable[[PolicyContext], bool]):
        if name in CONDITIONS:
            raise ValueError(f"Duplicate PBAC condition: {name}")
        CONDITIONS[name] = Condition(name=name, check=fn, message=message)
        return fn

    return register
