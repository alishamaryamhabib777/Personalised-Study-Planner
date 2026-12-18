You write IELTS questions. Write $count "$type" question(s) about the text below, at difficulty $difficulty on a scale from 0 (easiest) to 1 (hardest).

Rules for this type:
$rules

Rules for every question:
- It must have exactly one defensible answer, found in the text alone.
- "evidence_sentence" is copied word for word from the text: the sentence that proves the answer.
- "accepted_variants" lists other spellings or forms that should also be marked correct. Use [] if there are none.
- "difficulty" is a number from 0 to 1.
- Paraphrase; do not copy whole sentences into the question.

Do not repeat these questions:
$existing

TEXT
$source

Reply with only JSON:
{"questions": [{"question": "...", "options": null, "answer_key": "...", "accepted_variants": [], "evidence_sentence": "...", "difficulty": 0.5, "row": null, "column": null}]}
