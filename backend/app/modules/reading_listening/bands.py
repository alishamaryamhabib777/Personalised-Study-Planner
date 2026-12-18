"""Raw score to band. The table is config/band_tables.json."""

import json
import math
from pathlib import Path

_TABLES = json.loads(
    (Path(__file__).parent / "config" / "band_tables.json").read_text(encoding="utf-8")
)
FULL_TEST = 40


def scaled_score(correct: int, total: int) -> int:
    """Scale a short set up to a score out of 40, rounding halves up."""
    if total < 1 or not 0 <= correct <= total:
        raise ValueError("need 0 <= correct <= total and total >= 1")
    return math.floor(correct / total * FULL_TEST + 0.5)


def band_for(skill: str, module_type: str, raw: int) -> float:
    """Band for a raw score out of 40."""
    for minimum, band in _TABLES[skill][module_type]:
        if raw >= minimum:
            return float(band)
    raise ValueError(f"no band for a raw score of {raw}")
