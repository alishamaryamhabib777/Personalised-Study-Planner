"""Stand-ins and helpers for the generator tests."""

import json
import re

ANSWERS = {"answer_key", "evidence_sentence", "accepted_variants", "difficulty"}


class FakeLlm:
    """Answers like a chat model, from the prompt. `bad` drafts come first."""

    def __init__(self, text, drafts, validator_misses=()):
        self.text = text
        self.drafts = list(drafts)
        self.keys = {d["question"]: d["answer_key"] for d in drafts}
        self.misses = set(validator_misses)
        self.prompts = []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        if prompt.startswith("You check"):
            shown = json.loads(prompt.split("QUESTIONS\n")[1].split("\n\nReply")[0])
            return json.dumps(
                {
                    "answers": [
                        {
                            "id": q["id"],
                            "answer": "CANNOT ANSWER"
                            if q["question"] in self.misses
                            else self.keys[q["question"]],
                        }
                        for q in shown
                    ]
                }
            )
        if prompt.startswith("You write IELTS questions"):
            count = int(re.search(r"Write (\d+) ", prompt).group(1))
            batch, self.drafts = self.drafts[:count], self.drafts[count:]
            return "```json\n" + json.dumps({"questions": batch}) + "\n```"
        return json.dumps(self.text)


def use(monkeypatch, module, llm):
    monkeypatch.setattr(module, "get_chat_model", lambda: llm)


def post(client, skill, **settings):
    return client.post(f"/api/{skill}/generate", json={"user_id": "u_1"} | settings)


def assert_hides_answers(client, skill):
    body = post(client, skill).get_json()
    again = client.get(f"/api/{skill}/content/{body['content_id']}?user_id=u_1").get_json()
    for reply in (body, again):
        assert reply["questions"]
        assert not any(ANSWERS & set(q) for q in reply["questions"])
        assert "answer_key" not in reply and "transcript" not in reply


def check_sample(skill, rows, source):
    """A bundled set must follow the same rules as a generated one."""
    from app.modules.reading_listening.chain import find_problem
    from app.modules.reading_listening.schemas import TYPES, Question
    from app.modules.reading_listening.scoring import mark

    for row in rows:
        q = Question(id="q", sub_skill=f"{skill}.{row['type']}", **row)
        assert find_problem(q, source) is None, q.question
        assert mark(q, q.answer_key).correct
        assert (q.max_words == 2) == (TYPES[skill][q.type].kind == "text")
