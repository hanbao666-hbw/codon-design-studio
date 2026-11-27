"""Aho-Corasick 多模式匹配自动机。

用于在密码子动态规划中把"禁用局部序列模式"压缩成有限状态，
使含酶切位点、同聚物等约束的优化问题可以精确求解。
"""

from __future__ import annotations

from collections import deque

BASE_INDEX = {"A": 0, "C": 1, "G": 2, "T": 3}
BASES = "ACGT"


class AhoCorasick:
    """AC 自动机，构建完成后提供完整的 goto 转移表。"""

    def __init__(self, patterns: list[str] | tuple[str, ...] | set[str]) -> None:
        self.patterns: tuple[str, ...] = tuple(sorted({p.upper() for p in patterns if p}))
        self._goto: list[list[int]] = [[-1] * 4]
        self._fail: list[int] = [0]
        self._output: list[bool] = [False]
        for pattern in self.patterns:
            self._insert(pattern)
        self._build_failure_links()

    def _insert(self, pattern: str) -> None:
        state = 0
        for base in pattern:
            index = BASE_INDEX[base]
            nxt = self._goto[state][index]
            if nxt == -1:
                nxt = len(self._goto)
                self._goto[state][index] = nxt
                self._goto.append([-1] * 4)
                self._fail.append(0)
                self._output.append(False)
            state = nxt
        self._output[state] = True

    def _build_failure_links(self) -> None:
        queue: deque[int] = deque()
        for index in range(4):
            child = self._goto[0][index]
            if child == -1:
                self._goto[0][index] = 0
            else:
                self._fail[child] = 0
                queue.append(child)
        while queue:
            state = queue.popleft()
            if self._output[self._fail[state]]:
                self._output[state] = True
            for index in range(4):
                child = self._goto[state][index]
                if child == -1:
                    self._goto[state][index] = self._goto[self._fail[state]][index]
                else:
                    self._fail[child] = self._goto[self._fail[state]][index]
                    queue.append(child)

    @property
    def n_states(self) -> int:
        return len(self._goto)

    @property
    def max_pattern_len(self) -> int:
        return max((len(p) for p in self.patterns), default=0)

    def step(self, state: int, base: str) -> int:
        """读入一个碱基后的状态。"""
        return self._goto[state][BASE_INDEX[base]]

    def advance(self, state: int, text: str) -> int:
        for base in text:
            state = self._goto[state][BASE_INDEX[base]]
        return state

    def is_terminal(self, state: int) -> bool:
        """该状态是否命中任一模式（含通过失败链继承的命中）。"""
        return self._output[state]

    def match_any(self, text: str) -> bool:
        """文本中是否出现任一模式。"""
        state = 0
        for base in text:
            state = self._goto[state][BASE_INDEX[base]]
            if self._output[state]:
                return True
        return False

    def find_all(self, text: str) -> list[tuple[int, str]]:
        """返回全部命中 (起始位置, 模式)，模式为能匹配的最长模式。"""
        hits: list[tuple[int, str]] = []
        state = 0
        for index, base in enumerate(text):
            state = self._goto[state][BASE_INDEX[base]]
            if self._output[state]:
                for length in range(1, min(self.max_pattern_len, index + 1) + 1):
                    candidate = text[index - length + 1 : index + 1]
                    if candidate in self.patterns:
                        hits.append((index - length + 1, candidate))
                        break
        return hits
