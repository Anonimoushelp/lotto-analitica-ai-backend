from __future__ import annotations

from urllib.parse import urlparse

from app.sources.registry import get_source_spec


STATISTICAL_RULES = {
    "BALOTO": {"draw_type": "BALOTO", "main_count": 5, "main_min": 1, "main_max": 43, "bonus_count": 1, "bonus_min": 1, "bonus_max": 16},
    "REVANCHA": {"draw_type": "REVANCHA", "main_count": 5, "main_min": 1, "main_max": 43, "bonus_count": 1, "bonus_min": 1, "bonus_max": 16},
    "MILOTO": {"draw_type": "MILOTO", "main_count": 5, "main_min": 1, "main_max": 39, "bonus_count": 0},
}


def is_statistics_eligible_draw(draw, lottery_code: str | None) -> bool:
    """Fail closed unless source provenance and the verified game matrix pass."""
    if not lottery_code:
        return False

    normalized_code = lottery_code.strip().upper()
    rules = STATISTICAL_RULES.get(normalized_code)
    if rules is None:
        return False

    try:
        source_spec = get_source_spec(normalized_code)
    except KeyError:
        return False

    if not source_spec.primary_verified or not source_spec.primary_url:
        return False
    if rules["draw_type"] not in source_spec.draw_types:
        return False
    if getattr(draw, "draw_type", None) != rules["draw_type"]:
        return False

    metadata = draw.metadata_json or {}
    validation = draw.validation_json or {}
    if metadata.get("source_verified") is not True:
        return False
    if validation.get("format_valid") is not True:
        return False
    if validation.get("date_valid") is not True:
        return False
    if metadata.get("quarantined") is True:
        return False
    if validation.get("eligibility") == "quarantined":
        return False
    if metadata.get("date_inferred_from_draw_schedule") is True:
        return False
    if validation.get("date_inferred_from_draw_schedule") is True:
        return False

    numbers = draw.main_numbers
    if not isinstance(numbers, list) or len(numbers) != rules["main_count"]:
        return False
    if any(isinstance(number, bool) or not isinstance(number, int) for number in numbers):
        return False
    if len(numbers) != len(set(numbers)):
        return False
    if any(number < rules["main_min"] or number > rules["main_max"] for number in numbers):
        return False

    bonus = draw.bonus_numbers
    if rules["bonus_count"] == 0:
        if bonus not in (None, []):
            return False
    else:
        if not isinstance(bonus, list) or len(bonus) != rules["bonus_count"]:
            return False
        if any(isinstance(number, bool) or not isinstance(number, int) for number in bonus):
            return False
        if len(bonus) != len(set(bonus)):
            return False
        if any(number < rules["bonus_min"] or number > rules["bonus_max"] for number in bonus):
            return False

    source_url = urlparse(str(draw.source_url or ""))
    primary_url = urlparse(source_spec.primary_url)
    source_host = (source_url.hostname or "").casefold().removeprefix("www.")
    primary_host = (primary_url.hostname or "").casefold().removeprefix("www.")
    if (
        source_url.scheme != "https"
        or not source_host
        or not primary_host
        or not (source_host == primary_host or source_host.endswith("." + primary_host))
    ):
        return False

    raw_result = metadata.get("raw_result")
    if (
        isinstance(raw_result, str)
        and len(raw_result) == 4
        and raw_result.isdigit()
        and len(numbers) == 1
        and int(raw_result) != numbers[0]
    ):
        return False

    return True
