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


# Fallback Task 1 topics, for when no LLM is set up or its answer is unusable.
# Line and bar charts show one measure changing over five years.
TREND_TOPICS = [
    ("Use of public transport", "the percentage of residents who used public transport each week"),
    ("Internet use at home", "the percentage of households with internet access"),
    ("Household recycling", "the percentage of household waste that was recycled"),
    ("Renewable electricity", "the share of electricity produced from renewable sources"),
    ("Weekly exercise", "the percentage of adults who exercised at least once a week"),
    ("Online shopping", "the percentage of retail sales made online"),
]
# Pie charts show the parts of one whole in a single year, adding up to 100%.
SHARE_TOPICS = [
    (
        "How people travelled to work",
        "how people in a city travelled to work",
        ["Car", "Bus", "Train", "Bicycle", "Walking"],
    ),
    (
        "Household spending",
        "how an average household spent its income",
        ["Housing", "Food", "Transport", "Leisure", "Other"],
    ),
    (
        "Sources of electricity",
        "where a country's electricity came from",
        ["Gas", "Coal", "Wind", "Solar", "Hydro"],
    ),
    (
        "Students' free time",
        "how university students spent their free time",
        ["Social media", "Sport", "Part-time work", "Reading", "Other"],
    ),
]
YEARS = ["2019", "2020", "2021", "2022", "2023"]


def _trend(rng: random.Random) -> list[int]:
    values = [rng.randint(20, 55)]
    for _ in range(4):
        values.append(max(10, min(90, values[-1] + rng.randint(-8, 12))))
    return values


def _shares(rng: random.Random, parts: int) -> list[int]:
    """Whole percentages for each part that add up to exactly 100."""
    weights = [rng.uniform(1, 6) for _ in range(parts)]
    raw = [w / sum(weights) * 100 for w in weights]
    values = [max(3, round(v)) for v in raw]
    values[values.index(max(values))] += 100 - sum(values)
    return values


def _ai_chart(chart: str, topic: str | None) -> dict[str, Any] | None:
    """Ask the LLM for a fresh chart topic and data; None when unavailable or unusable."""
    llm = get_chat_model(temperature=0.9)
    if llm is None:
        return None
    if chart == "pie":
        shape = (
            "a pie chart: one whole split into exactly 5 parts in 2023. "
            "'labels' are the 5 part names (1-3 words each), 'values' are 5 whole "
            "percentages that add up to 100"
        )
    else:
        shape = (
            "a chart of one percentage changing over the years 2019-2023 in one city. "
            "'values' are 5 whole percentages between 5 and 95, one per year"
        )
    prompt = (
        "Invent data for an original IELTS Academic Writing Task 1 question, as "
        f"{shape}. Topic preference: {topic or 'any everyday social or economic topic'}. "
        "Return only JSON with keys 'title' (short chart title), 'what' (a lowercase "
        "phrase completing 'The chart below shows ...', without any years), "
        "'labels' and 'values'."
    )
    try:
        text = response_text(llm.invoke(prompt))
        match = re.search(r"\{.*\}", re.sub(r"```(?:json)?", "", text), re.DOTALL)
        data = json.loads(match.group(0)) if match else {}
        title, what = str(data["title"]).strip(), str(data["what"]).strip().rstrip(".")
        values = [round(float(v)) for v in data["values"]]
        if not title or not what or len(values) != 5:
            raise ValueError("chart data has the wrong shape")
        if chart == "pie":
            labels = [str(label).strip() for label in data["labels"]]
            if len(labels) != 5 or not all(labels) or min(values) <= 0:
                raise ValueError("pie data is unusable")
            # Make the shares add up to exactly 100 whatever the model returned.
            values = [max(1, round(v / sum(values) * 100)) for v in values]
            values[values.index(max(values))] += 100 - sum(values)
        else:
            labels = YEARS
            if not all(1 <= v <= 99 for v in values):
                raise ValueError("percentages out of range")
        return {"title": title, "what": what, "labels": labels, "values": values}
    except Exception:  # noqa: BLE001 - the built-in topics keep practice available
        logger.exception("Task 1 chart generation failed; using the built-in topics")
        return None


def build_task1(
    chart: str,
    module_type: str,
    topic: str | None,
    seed: int | None,
) -> dict[str, Any]:
    rng = random.Random(seed if seed is not None else random.SystemRandom().randrange(10**9))
    # A seed asks for a repeatable chart, so only unseeded requests go to the LLM.
    ai = _ai_chart(chart, topic) if seed is None else None
    if chart == "pie":
        if ai:
            title, what, labels, values = ai["title"], ai["what"], ai["labels"], ai["values"]
        else:
            title, what, labels = rng.choice(SHARE_TOPICS)
            values = _shares(rng, len(labels))
        prompt = (
            f"The pie chart below shows {what} in 2023. "
            "Summarise the information by selecting and reporting the main features, "
            "and make comparisons where relevant."
        )
        series_name = "Share (%)"
    else:
        if ai:
            title, what, labels, values = ai["title"], ai["what"], ai["labels"], ai["values"]
        elif topic:
            title, what = topic.strip().capitalize(), f"the percentage for {topic.strip().lower()}"
            labels, values = YEARS, _trend(rng)
        else:
            title, what = rng.choice(TREND_TOPICS)
            labels, values = YEARS, _trend(rng)
        kind = "bar chart" if chart == "bar" else "line graph"
        prompt = (
            f"The {kind} below shows {what} in one city between 2019 and 2023. "
            "Summarise the information by selecting and reporting the main features, "
            "and make comparisons where relevant."
        )
        series_name = "Percentage"
    chart_payload: dict[str, Any] = {
        "type": chart,
        "title": title,
        "labels": labels,
        "series": [{"name": series_name, "values": values}],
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
            ax.pie(values, labels=labels, autopct="%1.0f%%", startangle=90, counterclock=False)
            ax.axis("equal")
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
