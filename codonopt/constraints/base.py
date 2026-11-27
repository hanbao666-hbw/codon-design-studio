"""约束的公共抽象。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Violation:
    """一条约束违规记录。"""

    rule: str
    position: int | None
    detail: str

    def __str__(self) -> str:
        where = "" if self.position is None else f" @{self.position}"
        return f"[{self.rule}]{where} {self.detail}"


class Constraint:
    """约束基类。

    两类接口：
    - ``check(nt)``：朴素扫描，用于校验与报告（也是独立校验器的实现路径）
    - ``patterns()``：能被自动机表达的禁用模式，用于精确 DP
    """

    name: str = "constraint"

    def check(self, nt: str) -> list[Violation]:  # pragma: no cover - 抽象方法
        raise NotImplementedError

    def patterns(self) -> tuple[str, ...]:
        return ()

    @property
    def max_pattern_len(self) -> int:
        patterns = self.patterns()
        return max((len(p) for p in patterns), default=0)
