"""精确求解：Aho-Corasick 自动机状态上的动态规划。

在该约束子集（全部为局部模式约束）下，DP 给出的是全局最优解。
"""

from __future__ import annotations

from math import log

from ..automaton import AhoCorasick
from ..tables import Host

NEG_INF = float("-inf")


def _advance_checked(automaton: AhoCorasick, state: int, codon: str) -> int:
    """读入一个密码子；若中途命中禁用模式返回 -1。"""
    for base in codon:
        state = automaton.step(state, base)
        if automaton.is_terminal(state):
            return -1
    return state


def solve(protein: str, host: Host, automaton: AhoCorasick) -> list[str] | None:
    """返回满足模式约束且对数适应度最大的密码子序列；不可行时返回 None。"""
    codon_sets = [host.codons_for(amino_acid) for amino_acid in protein]
    weights = host.weights

    all_codons = sorted({codon for codons in codon_sets for codon in codons})
    codon_index = {codon: i for i, codon in enumerate(all_codons)}
    # 终止密码子适应度为 0，不参与 CAI，也不影响最优性
    log_weights = [log(weights[c]) if weights[c] > 0 else 0.0 for c in all_codons]

    n_states = automaton.n_states
    # 转移表：transition[密码子下标][状态] -> 下一状态，-1 表示不可用
    transition = [
        [_advance_checked(automaton, state, codon) for state in range(n_states)]
        for codon in all_codons
    ]

    # dp[state] = 到达当前位点、自动机处于 state 时的最大对数适应度
    dp = [NEG_INF] * n_states
    dp[0] = 0.0
    back: list[list[tuple[int, int]]] = []

    for codons in codon_sets:
        next_dp = [NEG_INF] * n_states
        back_ptr = [(-1, -1)] * n_states
        candidate_indices = [codon_index[codon] for codon in codons]
        for state, value in enumerate(dp):
            if value == NEG_INF:
                continue
            for candidate in candidate_indices:
                next_state = transition[candidate][state]
                if next_state < 0:
                    continue
                score = value + log_weights[candidate]
                if score > next_dp[next_state]:
                    next_dp[next_state] = score
                    back_ptr[next_state] = (candidate, state)
        dp = next_dp
        back.append(back_ptr)

    best_state = max(range(n_states), key=lambda s: dp[s])
    if dp[best_state] == NEG_INF:
        return None

    result = [""] * len(codon_sets)
    state = best_state
    for position in range(len(codon_sets) - 1, -1, -1):
        candidate, previous = back[position][state]
        result[position] = all_codons[candidate]
        state = previous
    return result


def unconstrained_upper_bound(protein: str, host: Host) -> list[str]:
    """无约束最优解：逐位取适应度最高的密码子，用作 CAI 上界参考。"""
    return [host.preferred(amino_acid) for amino_acid in protein]
