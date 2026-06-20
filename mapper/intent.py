"""Intent classifier — map NL question to a canonical ShapeId.

This file is your responsibility. Read the 15 supported shapes in
`shapes.ShapeId` and `shapes.CANONICAL_CYPHER`, then implement
`detect_shape` so that each of the 15 canonical eval questions in
`data/eval_questions.jsonl` is classified to the gold shape, and
adversarial / off-template questions return None.

The deterministic mapper is the production-discipline arm of M9B; a
classifier that returns the wrong shape on a supported question is a
real bug, and a classifier that returns a confident answer on an
off-template question is the silent-failure mode the Reading warns
against. Prefer None over a false positive.
"""

import re

from .shapes import ShapeId
from .slots import AUTHORS, CUISINES, INGREDIENTS, TECHNIQUES, _find_vocab, _term_pattern


def _has_ingredient_cue(text: str) -> bool:
    for ingredient in sorted(INGREDIENTS, key=len, reverse=True):
        pattern = r"(?:\buse\b|\buses\b|\busing\b|\bwith\b)\s+" + _term_pattern(ingredient)
        if re.search(pattern, text):
            return True
    return False


def _has_technique(text: str) -> bool:
    return _find_vocab(text, TECHNIQUES) is not None


def _has_author_cue(text: str) -> bool:
    for author in AUTHORS:
        if re.search(r"\bby\s+(?:author\s+)?" + _term_pattern(author), text):
            return True
    return False


def detect_shape(question: str) -> ShapeId | None:
    """Classify the question into one of the 15 ShapeId values, or None.

    Suggested approach: a small set of keyword / regex rules over the
    question text that match the shape vocabulary used by the recipe
    KG. Look for cues such as:
      - "by author <name>", "by <Name>"   → author shapes
      - "<cuisine name>"                  → cuisine shapes
      - "use <ingredient>", "with <ingredient>" → ingredient shapes
      - "but not <ingredient>"            → q14 (negation)
      - "ranked by popularity" / "most popular" → q9
      - "under <N> minutes"               → q10
      - "ingredients used in"             → q11 (inverse)
      - "authors of"                      → q12
      - "or any subtype" / "or any kind"  → q13
      - "optionally tagged"               → q15
      - "require <technique>"             → q7

    For cuisines and ingredients, you can use the schema label vocabulary
    (Cuisine.name values, Ingredient.name values) to disambiguate which
    slot type the question is naming. A spaCy NER pass on PERSON entities
    helps for q2 / q8.

    Returns None when no rule fires — the orchestrator raises
    UnsupportedQueryError in that case, which is the correct behaviour
    for an out-of-scope question.
    """
    text = question.lower().strip()
    cuisine = _find_vocab(question, CUISINES)
    has_ingredient = _has_ingredient_cue(text)

    if re.search(r"\boptionally tagged\b", text) and _has_technique(text):
        return ShapeId.Q15
    if re.search(r"\bunder\s+\d+\s*minutes\b", text):
        return ShapeId.Q10
    if "but not" in text or re.search(r"\bwithout\b", text):
        return ShapeId.Q14 if has_ingredient else None
    if re.search(r"\bor any (?:subtype|kind)\b", text):
        return ShapeId.Q13 if has_ingredient else None
    if re.search(r"\bauthors of\b", text) and cuisine:
        return ShapeId.Q12
    if re.search(r"\bingredients used in\b", text) and cuisine:
        return ShapeId.Q11
    if re.search(r"\b(?:ranked by popularity|most popular)\b", text) and cuisine:
        return ShapeId.Q9
    if re.search(r"\brequires?\b", text) and _has_technique(text):
        return ShapeId.Q7
    has_author = _has_author_cue(text)
    if has_author and has_ingredient:
        return ShapeId.Q8
    if has_author:
        return ShapeId.Q2
    if cuisine and has_ingredient:
        return ShapeId.Q6 if cuisine == "Chinese" else ShapeId.Q5
    if has_ingredient:
        return ShapeId.Q1
    if cuisine:
        return ShapeId.Q4 if cuisine == "Asian" else ShapeId.Q3
    return None
