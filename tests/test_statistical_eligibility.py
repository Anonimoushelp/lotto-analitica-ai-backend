from datetime import date
from types import SimpleNamespace

import pytest

from app.services.statistical_eligibility import is_statistics_eligible_draw


def make_draw(**overrides):
    values = {
        "draw_date": date(2026, 12, 1),
        "draw_number": "2712",
        "draw_type": "BALOTO",
        "main_numbers": [1, 2, 3, 4, 5],
        "bonus_numbers": [6],
        "source_url": "https://www.baloto.com/resultados-baloto/2712",
        "metadata_json": {"source_verified": True},
        "validation_json": {"format_valid": True, "date_valid": True},
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_accepts_draw_with_verified_primary_source_and_valid_contract():
    assert is_statistics_eligible_draw(make_draw(), "BALOTO") is True
    assert is_statistics_eligible_draw(
        make_draw(
            draw_type="MILOTO",
            main_numbers=[1, 2, 3, 4, 5],
            bonus_numbers=None,
            source_url="https://www.baloto.com/miloto/resultados/?page=1",
        ),
        "MILOTO",
    ) is True


@pytest.mark.parametrize(
    "draw",
    [
        make_draw(metadata_json={"source_verified": False}),
        make_draw(validation_json={"format_valid": False, "date_valid": True}),
        make_draw(validation_json={"format_valid": True, "date_valid": False}),
        make_draw(metadata_json={"source_verified": True, "quarantined": True}),
        make_draw(
            metadata_json={
                "source_verified": True,
                "date_inferred_from_draw_schedule": True,
            }
        ),
        make_draw(source_url="http://www.baloto.com/resultados-baloto/2712"),
        make_draw(source_url="https://unofficial.example/results"),
        make_draw(
            main_numbers=[2976],
            metadata_json={"source_verified": True, "raw_result": "8362"},
        ),
        make_draw(main_numbers=[]),
        make_draw(main_numbers=[1, 2, 3, 4]),
        make_draw(main_numbers=[1, 2, 3, 4, 44]),
        make_draw(main_numbers=[1, 2, 3, 4, 4]),
        make_draw(bonus_numbers=[]),
        make_draw(draw_type="REVANCHA"),
    ],
)
def test_rejects_unverified_or_inconsistent_draws(draw):
    assert is_statistics_eligible_draw(draw, "BALOTO") is False


def test_rejects_lotteries_without_verified_primary_source():
    assert is_statistics_eligible_draw(make_draw(), "ANTIOQUENITA") is False


def test_rejects_unknown_lottery_source():
    assert is_statistics_eligible_draw(make_draw(), "UNKNOWN") is False
