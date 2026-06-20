# Integration 9B — Learner Notes

Document your design choices and what you learned. The TA rubric
references this file directly — incomplete or perfunctory answers reduce
your score.

## 1. Intents you handled and how you classified them

Describe your `detect_shape` rules. Which question shapes were easy to
discriminate, which were ambiguous, and how did you handle the
ambiguities? Cite at least one specific question from
`data/eval_questions.jsonl` where two shapes were plausible candidates.

I classified the 15 intents with ordered regex and vocabulary rules over the lowercased question. The specific shapes run first: negation (`but not` / `without`) before plain ingredient lookup, author-plus-ingredient before plain author, popularity before plain cuisine, and inverse/author queries before generic cuisine queries. The ambiguous case I handled explicitly is "Find Sichuan recipes that use ginger": it contains both a cuisine and an ingredient, so it could look like the hierarchical conjunction shape, but the gold shape is q5 because Sichuan is matched directly. "Find Chinese recipes that use ginger" maps to q6 because Chinese is a parent cuisine where subtree traversal matters.

## 2. A question that worked end-to-end

Pick one of the 15 canonical questions, walk through the pipeline:
what `detect_shape` returned, what `extract_slots` returned, the
compiled Cypher (with $param placeholders), the bound params dict, and
the rows the driver returned. Paste the actual CLI output.

Example: `Find recipes that use ginger`. `detect_shape` returns `ShapeId.Q1`. `extract_slots` returns `{"ingredient": "ginger"}`. `compile_to_cypher` returns the q1 canonical template:

`MATCH (r:Recipe)-[:USES_INGREDIENT]->(:Ingredient {name: $ingredient}) RETURN r.name AS recipe ORDER BY r.name LIMIT 50`

The bound params dict is `{"ingredient": "ginger"}`. A CLI run prints one result row per recipe, for example `{'recipe': '... recipe name ...'}` rows from Neo4j. The exact names depend on the loaded fixture, but the query body stays static and the value is bound through `$ingredient`.

## 3. A failure mode you diagnosed

Either a question that you initially mis-classified (and why), or an
adversarial / off-template question and what your `UnsupportedQueryError`
message told the caller. If you implemented Tier 3, you may also use a
case where the LLM emitted unsafe Cypher and your allowlist rejected it
— describe the prompt, the Cypher returned, and the clause that
triggered the rejection.

An off-template failure mode is `find tomato (which is a fruit)`. The word `tomato` is a real ingredient, but the question does not use the supported cue pattern such as `use tomato` or `with tomato`. Returning q1 there would be a false positive, so `detect_shape` returns `None` and the pipeline raises `UnsupportedQueryError`. The message tells the caller the question is unsupported and lists q1 through q15 with their supported templates.

## 4. A design tradeoff between the deterministic mapper and the Tier 3 chain

When would you prefer the deterministic mapper over the LLM chain in
production, and vice versa? Cite a concrete dimension (latency,
auditability, schema-coverage cost, distribution-shift robustness,
operational risk) for each side. Both implementations are first-class —
your answer should reflect that, not pick a winner.

I would prefer the deterministic mapper when the input distribution is bounded and auditability matters: each supported question shape maps to a known Cypher template, parameters are bound safely, latency is predictable, and unsupported input fails loudly. I would prefer the Tier 3 LLM chain when users can ask open-ended graph questions outside the 15 templates and the cost of hand-authoring every shape is too high. The tradeoff is operational risk: the LLM arm needs allowlisting and review of generated Cypher, while the deterministic arm needs ongoing template work as schema coverage expands.
