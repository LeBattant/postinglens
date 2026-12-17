"""Checks in code for the judge's exact rules (eval/explanation_checks.py, ADR-020)."""

from typing import Any

import pytest

from app.llm.prompts import load_prompt
from app.services.matching import MatchScores, score_match
from eval.explanation_checks import (
    FIELD_NAMES,
    ONE_INTERNAL_TERM,
    SEVERAL_INTERNAL_TERMS,
    check,
    final_grades,
    sentences,
    verdict_word,
)
from eval.judge import JudgeVerdict, Problem
from eval.judge_set import TODAY, load_pairs, load_profiles, postings

PAIR = load_pairs()[0]
BASE = score_match(postings()[PAIR.posting], load_profiles()[PAIR.profile], today=TODAY)


def scores(overall: int, missing_required: list[str] | None = None) -> MatchScores:
    return BASE.model_copy(update={"overall": overall, "missing_required": missing_required or []})


def problems(text: str, s: MatchScores | None = None) -> dict[Problem, str]:
    return {f.problem: f.evidence for f in check(text, s or scores(85))}


def verdict(faithfulness: int, usefulness: int, found: list[str] | None = None) -> JudgeVerdict:
    data: dict[str, Any] = {
        "faithfulness": {"reasons": "x", "score": faithfulness},
        "usefulness": {"reasons": "x", "score": usefulness},
        "problems": found or [],
    }
    return JudgeVerdict.model_validate(data)


# --- internal terms --------------------------------------------------------------------------


def test_field_names_are_the_schemas_names_with_an_underscore() -> None:
    assert {"work_mode", "years_of_experience", "missing_required"} <= FIELD_NAMES
    assert "languages" not in FIELD_NAMES and "location" not in FIELD_NAMES  # ordinary words


def test_one_field_name_caps_usefulness_at_3_and_several_at_2() -> None:
    one = check("Your work_mode preference fits.", scores(85))
    several = check("No missing_required skills, and your work_mode fits.", scores(85))

    assert [(f.problem, f.evidence, f.cap) for f in one] == [
        (Problem.INTERNAL_TERMS, "work_mode", ONE_INTERNAL_TERM)
    ]
    assert several[0].evidence == "missing_required, work_mode"
    assert several[0].cap == SEVERAL_INTERNAL_TERMS


def test_ordinary_words_and_other_underscored_words_are_not_internal_terms() -> None:
    text = "Your languages and location fit; the snake_case style is not a field of ours."

    assert Problem.INTERNAL_TERMS not in problems(text)


# --- the verdict word ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("first", "s", "flagged"),
    [
        ("You are a strong fit for this role.", scores(72), True),  # below 80
        ("You are a strong fit for this role.", scores(89, ["Vue.js"]), True),  # a missing skill
        ("You are a strong fit for this role.", scores(89), False),
        ("You are an excellent fit (100).", scores(100), False),
        ("Your strongest matches are Python and Go.", scores(60), False),  # "strongest" is not
        ("You are a solid fit for this role.", scores(45), True),  # positive below 50
        ("You are a solid fit for this role.", scores(67), False),
        ("You are a moderate fit for this role.", scores(45), False),
    ],
)
def test_the_verdict_must_fit_the_score(first: str, s: MatchScores, flagged: bool) -> None:
    assert (Problem.VERDICT_MISMATCH in problems(first, s)) is flagged


def test_only_the_first_sentence_carries_the_verdict() -> None:
    text = "You are a moderate fit (60). Your strong Python skills stand out."

    assert Problem.VERDICT_MISMATCH not in problems(text, scores(60))


@pytest.mark.parametrize(
    ("first", "word"),
    [
        # gpt-5.4-mini's: "strong" is about something else than the fit (F25)
        (
            "You look like a solid but not complete fit for this Site Reliability Engineer role, "
            "with strong experience overall and several core matches.",
            "solid",
        ),
        (
            "You have a moderate fit for this Data Platform Engineer role: your experience and "
            "language alignment are strong, but several core requirements are missing.",
            "moderate",
        ),
        (
            "You are a decent fit for this Data Scientist role, with strong alignment on the core "
            "technical requirements and a few important gaps.",
            "decent",
        ),
        ("You are a strong technical match for this role, with solid overall fit.", "solid"),
        ("You are a moderate fit, with a strong match on Python.", "moderate"),
        # and the ways a verdict is written
        ("You look like a strong overall fit for this Junior Java role.", "strong"),
        ("You are a strong fit overall (72%) for this Principal Engineer role.", "strong"),
        ("Your overall fit is 76%, a strong match for this role.", "strong"),
        ("Your overall fit for this Backend Engineer role is very strong (94%).", "strong"),
        ("Your overall fit for this role is 72, which indicates a solid match.", "solid"),
        ("Your overall fit for this role is 60%.", None),
        ("You are not a strong fit for this role.", None),
    ],
)
def test_the_verdict_is_the_word_for_the_fit_itself(first: str, word: str | None) -> None:
    assert verdict_word(first) == word


@pytest.mark.parametrize(
    ("verdict_phrase", "s"),
    [
        ("a limited fit", scores(49)),
        ("a moderate fit", scores(50)),
        ("a good fit", scores(79)),
        ("a good fit", scores(90, ["Vue.js"])),
        ("a strong fit", scores(80)),
    ],
)
def test_the_verdicts_of_explain_v2_pass_the_check(verdict_phrase: str, s: MatchScores) -> None:
    assert f'"{verdict_phrase}"' in load_prompt("explain_v2").text
    text = f"You are {verdict_phrase} for this role ({s.overall})."

    assert verdict_word(text) == verdict_phrase.split()[1]
    assert check(text, s) == []


def test_the_evidence_says_why() -> None:
    assert problems("A strong fit.", scores(72))[Problem.VERDICT_MISMATCH] == (
        '"strong" with overall 72'
    )
    assert problems("A strong fit.", scores(90, ["Rust"]))[Problem.VERDICT_MISMATCH] == (
        '"strong" with missing required: Rust'
    )


# --- length ----------------------------------------------------------------------------------


def test_sentences_do_not_split_on_decimals_or_names() -> None:
    assert sentences("You have 8.2 years with Next.js and Node.js. You also know Go.") == [
        "You have 8.2 years with Next.js and Node.js.",
        "You also know Go.",
    ]


def test_more_than_five_sentences_is_too_long() -> None:
    assert Problem.TOO_LONG in problems(" ".join(["One sentence."] * 6))
    assert Problem.TOO_LONG not in problems(" ".join(["One sentence."] * 5))


# --- final grades ----------------------------------------------------------------------------


def test_a_proven_problem_lowers_the_judges_grade_to_the_rubrics_cap() -> None:
    found = check("You are a strong fit. Your work_mode fits.", scores(72))

    result = final_grades(verdict(5, 5), found)

    assert (result.faithfulness, result.usefulness) == (3, 3)
    assert result.problems == [Problem.INTERNAL_TERMS, Problem.VERDICT_MISMATCH]


def test_final_grades_are_never_raised_and_problems_are_not_doubled() -> None:
    found = check("Your work_mode fits.", scores(85))

    result = final_grades(verdict(2, 1, ["internal_terms", "no_priorities"]), found)

    assert (result.faithfulness, result.usefulness) == (2, 1)
    assert result.problems == [Problem.INTERNAL_TERMS, Problem.NO_PRIORITIES]


def test_no_findings_leave_the_judges_grades_alone() -> None:
    result = final_grades(verdict(4, 3), [])

    assert (result.faithfulness, result.usefulness, result.problems) == (4, 3, [])
