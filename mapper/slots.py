"""Slot extraction — fill the named slots a shape's Cypher template needs.

Each shape in `shapes.CANONICAL_CYPHER` carries `$param` placeholders.
Your `extract_slots(question, shape)` returns a dict whose keys are the
parameter names the template expects, e.g.:

  ShapeId.Q1 → {"ingredient": "ginger"}
  ShapeId.Q5 → {"cuisine": "Sichuan", "ingredient": "ginger"}
  ShapeId.Q9 → {"cuisine": "Italian"}
  ShapeId.Q10 → {"max_minutes": 30}
  ShapeId.Q14 → {"ingredient": "ginger", "exclude_ingredient": "garlic"}

See `data/eval_questions.jsonl` for the gold (question_text, shape, slots)
triples used by the autograder.
"""

import re

from .shapes import ShapeId


CUISINES = [
    "World",
    "Asian",
    "European",
    "Americas",
    "Chinese",
    "Japanese",
    "Indian",
    "Thai",
    "Sichuan",
    "Italian",
    "French",
    "Spanish",
    "Tuscan",
    "Sicilian",
    "Mexican",
    "NorthAmerican",
]

INGREDIENTS = [
    "ginger",
    "garlic",
    "basil",
    "orange",
    "turkey",
    "sage",
    "salt",
    "pepper",
    "peppercorn",
    "szechuan peppercorn",
    "chili",
    "tomato",
    "onion",
    "scallion",
    "soy sauce",
    "rice",
    "rice noodles",
    "wheat noodles",
    "egg",
    "chicken",
    "beef",
    "pork",
    "tofu",
    "shrimp",
    "fish",
    "lemon",
    "lime",
    "cilantro",
    "parsley",
    "thyme",
    "rosemary",
    "oregano",
    "flour",
    "butter",
    "cheese",
    "cream",
    "milk",
    "olive oil",
    "sesame oil",
    "vinegar",
]

AUTHORS = [
    "Maria Rossi",
    "Giovanni Ferri",
    "Chen Wei",
    "Li Mei",
    "Hiro Tanaka",
    "Priya Sharma",
    "Somchai Phan",
    "Pierre Dubois",
    "Carmen Lopez",
    "Diego Hernandez",
    "Basil Roy",
    "Sage Lindholm",
]

TECHNIQUES = [
    "wok",
    "braise",
    "saute",
    "roast",
    "grill",
    "steam",
    "fry",
    "bake",
    "boil",
    "simmer",
    "smoke",
    "poach",
]


def _term_pattern(term: str) -> str:
    return r"(?<!\w)" + re.escape(term.lower()).replace(r"\ ", r"\s+") + r"(?!\w)"


def _find_vocab(question: str, vocab: list[str]) -> str | None:
    text = question.lower()
    for term in sorted(vocab, key=len, reverse=True):
        if re.search(_term_pattern(term), text):
            return term
    return None


def _find_ingredient_with_cue(question: str, start: int = 0) -> str | None:
    text = question.lower()[start:]
    for ingredient in sorted(INGREDIENTS, key=len, reverse=True):
        pattern = r"(?:\buse\b|\buses\b|\busing\b|\bwith\b)\s+" + _term_pattern(ingredient)
        if re.search(pattern, text):
            return ingredient
    return None


def extract_slots(question: str, shape: ShapeId) -> dict:
    """Extract slot values for the given shape from the question text.

    Suggested approach:
      - spaCy NER for PERSON entities (q2, q8 author slot).
      - A short hand-authored vocabulary list of the cuisines and
        ingredients in the recipe KG — string-match the question against
        it case-insensitively. The lists are small (16 cuisines, 40
        ingredients) so a literal-match approach is fine.
      - For q10: a regex like `under (\\d+)\\s*minutes` to pull the
        integer threshold.
      - For q14: split the question on "but not" / "without" to get the
        positive and negative ingredient slots.

    Return a dict whose keys EXACTLY match the `$param` names in
    shapes.CANONICAL_CYPHER[shape]. Returning a slot dict missing a
    required parameter will surface as a Neo4j ParameterMissing error
    at query time — that is fail-loud and desired.

    Values must be the canonical form the KG uses (e.g., 'Italian' not
    'italian'; 'ginger' not 'Ginger'). Match against the schema vocabulary
    rather than echoing the surface form of the question.
    """
    if shape == ShapeId.Q1:
        return {"ingredient": _find_ingredient_with_cue(question)}
    if shape == ShapeId.Q2:
        return {"author": _find_vocab(question, AUTHORS)}
    if shape in (ShapeId.Q3, ShapeId.Q4, ShapeId.Q9, ShapeId.Q11, ShapeId.Q12):
        return {"cuisine": _find_vocab(question, CUISINES)}
    if shape in (ShapeId.Q5, ShapeId.Q6):
        return {
            "cuisine": _find_vocab(question, CUISINES),
            "ingredient": _find_ingredient_with_cue(question),
        }
    if shape == ShapeId.Q7:
        return {"technique": _find_vocab(question, TECHNIQUES)}
    if shape == ShapeId.Q8:
        return {
            "author": _find_vocab(question, AUTHORS),
            "ingredient": _find_ingredient_with_cue(question),
        }
    if shape == ShapeId.Q10:
        match = re.search(r"\bunder\s+(\d+)\s*minutes\b", question.lower())
        return {"max_minutes": int(match.group(1)) if match else None}
    if shape == ShapeId.Q13:
        return {"ingredient": _find_ingredient_with_cue(question)}
    if shape == ShapeId.Q14:
        parts = re.split(r"\b(?:but not|without)\b", question, maxsplit=1, flags=re.IGNORECASE)
        include = _find_ingredient_with_cue(parts[0])
        exclude = _find_vocab(parts[1], INGREDIENTS) if len(parts) > 1 else None
        return {"ingredient": include, "exclude_ingredient": exclude}
    if shape == ShapeId.Q15:
        return {"technique": _find_vocab(question, TECHNIQUES)}
    raise ValueError(f"Unknown shape: {shape}")
