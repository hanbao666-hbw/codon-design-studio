"""Aho-Corasick 自动机与朴素匹配的一致性。"""

from __future__ import annotations

import random

from codonopt.automaton import AhoCorasick


def _random_text(rng: random.Random, length: int) -> str:
    return "".join(rng.choice("ACGT") for _ in range(length))


def test_match_any_matches_bruteforce() -> None:
    rng = random.Random(20261127)
    patterns = ["ATG", "GATTACA", "CCCC", "TATA"]
    automaton = AhoCorasick(patterns)
    for _ in range(300):
        text = _random_text(rng, rng.randint(0, 40))
        expected = any(pattern in text for pattern in patterns)
        assert automaton.match_any(text) is expected


def test_find_all_reports_real_positions() -> None:
    automaton = AhoCorasick(["ATG", "GATTACA", "CCCC"])
    text = "AAATGGGATTACACCCC"
    for start, pattern in automaton.find_all(text):
        assert text[start : start + len(pattern)] == pattern


def test_terminal_inherits_from_failure_link() -> None:
    automaton = AhoCorasick(["AT", "GAT"])
    state = automaton.advance(0, "GAT")
    assert automaton.is_terminal(state)


def test_advance_equals_step_by_step() -> None:
    automaton = AhoCorasick(["ACGT", "TTAA"])
    for text in ["ACGTACGT", "TTTAA", "GGGG"]:
        state_step = 0
        for base in text:
            state_step = automaton.step(state_step, base)
        assert automaton.advance(0, text) == state_step


def test_empty_patterns_never_match() -> None:
    automaton = AhoCorasick([])
    assert automaton.n_states == 1
    assert automaton.match_any("ACGTACGT") is False
    assert automaton.max_pattern_len == 0
