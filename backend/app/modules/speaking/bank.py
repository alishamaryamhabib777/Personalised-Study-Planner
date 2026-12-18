"""Question bank + session builder for the three-part IELTS Speaking simulator.

This is a static bank so the module works without an LLM. TODO: replace/extend with an
LLM chain that writes fresh questions, and generate Part 3 follow-ups from the student's
actual Part 2 answer (the plan's "follows up on what the student said").
"""

import random
import uuid
from typing import Any

PART1_TOPICS: dict[str, list[str]] = {
    "hometown": [
        "Where is your hometown?",
        "What do you like most about your hometown?",
        "Has your hometown changed much in recent years?",
        "Would you recommend your hometown to visitors?",
        "Do you think you will live there in the future?",
    ],
    "work_study": [
        "Do you work or are you a student?",
        "Why did you choose that job or subject?",
        "What do you enjoy most about it?",
        "Is there anything you dislike about it?",
        "What would you like to do in the future?",
    ],
    "hobbies": [
        "What do you like to do in your free time?",
        "How long have you had this hobby?",
        "Do you prefer doing hobbies alone or with others?",
        "Is there a hobby you would like to try?",
        "Do people in your country have much free time?",
    ],
    "food": [
        "What kind of food do you enjoy eating?",
        "Do you like cooking?",
        "Do you prefer eating at home or in restaurants?",
        "Has your diet changed since you were a child?",
        "What is a traditional dish from your country?",
    ],
    "technology": [
        "How often do you use your phone?",
        "What do you mostly use the internet for?",
        "Do you think technology makes life easier?",
        "Have you ever had trouble with a piece of technology?",
        "Which gadget could you not live without?",
    ],
}

CUE_CARDS: list[dict[str, Any]] = [
    {
        "theme": "book",
        "topic": "Describe a book you enjoyed reading.",
        "points": [
            "what the book was",
            "when you read it",
            "what it was about",
            "and explain why you enjoyed it",
        ],
    },
    {
        "theme": "place",
        "topic": "Describe a place you visited that you would like to go back to.",
        "points": [
            "where it was",
            "when you went there",
            "what you did there",
            "and explain why you would like to return",
        ],
    },
    {
        "theme": "person",
        "topic": "Describe a person who has helped you.",
        "points": [
            "who the person is",
            "how you know them",
            "how they helped you",
            "and explain how you felt about it",
        ],
    },
]

PART3_BY_THEME: dict[str, list[str]] = {
    "book": [
        "Do you think people read less nowadays than in the past? Why?",
        "How might e-books change the way people read?",
        "Should schools make students read classic literature?",
    ],
    "place": [
        "Why do some people prefer to travel abroad rather than within their own country?",
        "What are the positive and negative effects of tourism on a place?",
        "How might travel change in the future?",
    ],
    "person": [
        "What qualities make someone a good mentor?",
        "Is it better to ask family or friends for help? Why?",
        "How has the way people support each other changed over time?",
    ],
}


def build_session(settings: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build one full simulator session.

    Optional settings (the planner's content agent can send these):
      topic: one of PART1_TOPICS keys; theme: one of CUE_CARDS themes; seed: int.
    """
    settings = settings or {}
    rng = random.Random(settings.get("seed"))

    topic = settings.get("topic")
    if topic not in PART1_TOPICS:
        topic = rng.choice(list(PART1_TOPICS))
    part1 = PART1_TOPICS[topic][: rng.choice([4, 5])]

    cards = [c for c in CUE_CARDS if c["theme"] == settings.get("theme")] or CUE_CARDS
    card = rng.choice(cards)

    return {
        "session_id": f"s_{uuid.uuid4().hex[:8]}",
        "settings": settings,
        "part1": {"topic": topic, "minutes": "4-5", "questions": part1},
        "part2": {
            "cue_card": {"topic": card["topic"], "points": card["points"]},
            "prep_seconds": 60,
            "max_speaking_seconds": 120,
        },
        "part3": {"questions": PART3_BY_THEME[card["theme"]]},
    }
