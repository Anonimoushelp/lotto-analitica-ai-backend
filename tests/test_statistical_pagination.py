from datetime import date
from types import SimpleNamespace

from app.services.statistical_service import StatisticalService


class PagedScalars:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class PagedSession:
    def __init__(self, rows):
        self.rows = rows
        self.offsets = []

    def scalars(self, statement):
        offset = statement._offset or 0
        limit = statement._limit_clause.value
        self.offsets.append(offset)
        return PagedScalars(self.rows[offset : offset + limit])


def make_draw(draw_id, *, eligible):
    return SimpleNamespace(
        id=draw_id,
        lottery_id=1,
        lottery=SimpleNamespace(code="BALOTO"),
        draw_date=date(2026, 1, 1),
        draw_type="BALOTO" if eligible else "UNKNOWN",
        main_numbers=[1, 2, 3, 4, 5],
        bonus_numbers=[6],
        source="official",
        source_url="https://www.baloto.com/resultados-baloto/2712",
        metadata_json={"source_verified": True},
        validation_json={"format_valid": True, "date_valid": True},
    )


def test_load_draws_paginates_past_old_ineligible_rows_before_cap():
    rows = [make_draw(index, eligible=False) for index in range(10_000)]
    rows.extend(
        [
            make_draw(10_001, eligible=True),
            make_draw(10_002, eligible=True),
        ]
    )
    db = PagedSession(rows)

    result = StatisticalService._load_draws(db, lottery_id=1)

    assert [draw.id for draw in result] == [10_001, 10_002]
    assert db.offsets == list(range(0, 11_000, 1_000))
