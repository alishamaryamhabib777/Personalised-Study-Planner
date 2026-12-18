"""Choose question types from the request settings."""

from collections.abc import Sequence

from .schemas import TYPES, GenerateSettings
from .sessions import RequestError

# In the planner's list but not built yet (Listening Section 2, a stretch goal).
# Practice on the closest type instead, and say so.
_SUBSTITUTES = {"listening.map_plan_completion": "note_completion"}


def pick_types(
    skill: str, settings: GenerateSettings, default: Sequence[str]
) -> tuple[list[str], str | None]:
    """The question types to write, and a notice if one was substituted."""
    wanted = [settings.sub_skill] if settings.sub_skill else settings.question_types
    if not wanted:
        return list(default), None
    types: list[str] = []
    notice = None
    for name in wanted:
        full = name if "." in name else f"{skill}.{name}"
        if full in _SUBSTITUTES:
            type_name = _SUBSTITUTES[full]
            notice = f"{full} is not available yet, so these are {type_name} questions."
        else:
            prefix, type_name = full.split(".", 1)
            if prefix != skill or type_name not in TYPES[skill]:
                raise RequestError(f"unknown or unavailable question type: {name}", 400)
        types.append(type_name)
    return list(dict.fromkeys(types)), notice
