import base64
import io
import json
import logging
import random
import re
from typing import Any

from app.llm import get_chat_model

from .llm_utils import response_text
from .schemas import GenerateRequest

logger = logging.getLogger(__name__)

TASK2_TOPICS = {
    "opinion": (
        "Some people believe that university education should focus on practical skills, "
        "while others think academic subjects are more important. "
        "To what extent do you agree or disagree?"
    ),
    "discussion": (
        "Some people prefer to work for themselves, while others prefer to work for an "
        "employer. Discuss both views and give your own opinion."
    ),
    "problem_solution": (
        "In many cities, traffic congestion and air pollution are increasing. "
        "What problems does this cause, and what measures could reduce them?"
    ),
    "advantages_disadvantages": (
        "Many students choose to study online rather than attend a traditional university. "
        "Discuss the advantages and disadvantages of this trend."
    ),
    "two_part": (
        "Technology is changing the way people communicate. Why is this happening, "
        "and what effects might it have on face-to-face relationships?"
    ),
}


def generate_task2_prompt(settings: GenerateRequest) -> dict[str, str]:
    """Generate an IELTS Task 2 question, with a bank prompt when no LLM is configured."""
    essay_type = settings.essay_type
    fallback = TASK2_TOPICS[essay_type]
    llm = get_chat_model(temperature=0.7)
    if llm is None:
        return {
            "essay_type": essay_type,
            "prompt": fallback,
            "topic": settings.topic or essay_type.replace("_", " "),
        }

    prompt = (
        "Create one original IELTS Writing Task 2 essay question. "
        f"Question type: {essay_type.replace('_', ' ')}. "
        f"Topic preference: {settings.topic or 'choose a current general-interest topic'}. "
        "Use natural IELTS exam wording and ask the candidate to do all parts required "
        "by the question type. Return only JSON with keys 'prompt' and 'topic'."
    )
    try:
        response = response_text(llm.invoke(prompt))
        match = re.search(r"\{.*\}", re.sub(r"```(?:json)?", "", response), re.DOTALL)
        data = json.loads(match.group(0)) if match else {}
        generated = data.get("prompt")
        topic = data.get("topic")
        if not isinstance(generated, str) or not generated.strip():
            raise ValueError("model response did not contain a prompt")
        return {
            "essay_type": essay_type,
            "prompt": generated.strip(),
            "topic": topic.strip()
            if isinstance(topic, str) and topic.strip()
            else (settings.topic or essay_type.replace("_", " ")),
        }
    except Exception:  # noqa: BLE001 - a prompt bank keeps practice available during LLM errors
        logger.exception("Task 2 prompt generation failed; using the built-in prompt bank")
        return {
            "essay_type": essay_type,
            "prompt": fallback,
            "topic": settings.topic or essay_type.replace("_", " "),
        }


def _chart(base64_name: str) -> tuple[list[str], list[int]]:
    labels = ["2019", "2020", "2021", "2022", "2023"]
    rng = random.Random(base64_name)
    values = [rng.randint(20, 55)]
    for _ in range(4):
        values.append(max(10, min(90, values[-1] + rng.randint(-8, 12))))
    return labels, values


def build_task1(
    chart: str,
    module_type: str,
    topic: str | None,
    seed: int,
) -> dict[str, Any]:
    labels, values = _chart(f"{topic or 'transport'}-{seed}")
    title = (topic or "use of public transport").title()
    prompt = (
        f"The chart below shows {title.lower()} in a city over five years. "
        "Summarise the main features and make comparisons where relevant."
    )
    chart_payload: dict[str, Any] = {
        "type": chart,
        "title": title,
        "labels": labels,
        "series": [{"name": "Percentage", "values": values}],
    }

    image: str | None = None
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(8, 4))
        if chart == "bar":
            ax.bar(labels, values, color="#4f46e5")
        elif chart == "pie":
            ax.pie(values, labels=labels, autopct="%1.1f%%")
        else:
            ax.plot(labels, values, marker="o", linewidth=2, color="#4f46e5")
            ax.fill_between(range(len(labels)), values, alpha=0.12)
        ax.set_title(title)
        if chart != "pie":  # a pie has no y-axis; the label would sit on a slice name
            ax.set_ylabel("Percentage")
        fig.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120)
        plt.close(fig)
        image = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    except ImportError:
        pass

    return {
        "task": 1,
        "module_type": module_type,
        "prompt": prompt,
        "chart": chart_payload,
        "chart_image": image,
        "answer_key": {
            "labels": labels,
            "values": values,
            "unit": "percent",
        },
    }


def build_prompt(settings: GenerateRequest) -> dict[str, Any]:
    if settings.task == 1:
        return build_task1(
            settings.chart,
            settings.module_type,
            settings.topic,
            settings.seed,
        )
    generated = generate_task2_prompt(settings)
    return {
        "task": 2,
        "module_type": settings.module_type,
        **generated,
        "answer_key": {},
    }
