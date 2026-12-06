from __future__ import annotations

from urllib.parse import urlparse

from app.sources.registry import get_source_spec


def is_statistics_eligible_draw(draw, lottery_code: str | None) -> bool:
    """Fail closed unless the draw matches a verified primary-source contract."""
    if not lottery_code:
        return False

    try:
        source_spec = get_source_spec(lottery_code)
    except KeyError:
        return False

    if not source_spec.primary_verified or not source_spec.primary_url:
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
    if not isinstance(numbers, list) or not numbers:
        return False

    source_url = urlparse(str(draw.source_url or ""))
    primary_url = urlparse(source_spec.primary_url)
    source_host = (source_url.hostname or "").casefold().removeprefix("www.")
    primary_host = (primary_url.hostname or "").casefold().removeprefix("www.")
    if (
        source_url.scheme != "https"
        or not source_host
        or not primary_host
        or not (
            source_host == primary_host
            or source_host.endswith("." + primary_host)
        )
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
