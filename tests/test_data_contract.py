import pandas as pd
import pytest

pytest.importorskip("pandera")

from app.data.contracts import RawApartmentSchema  # noqa: E402


def valid_frame():
    return pd.DataFrame(
        {
            "listing_id": ["APT_000001"],
            "listing_date": pd.to_datetime(["2024-01-01"]),
            "area_total": [55.0],
            "rooms": [2],
            "floor": [3],
            "floors_total": [9],
            "kitchen_area": [9.0],
            "metro_minutes": [12.0],
            "building_year": [2005],
            "district": ["central"],
            "price": [10_000_000.0],
        }
    )


def test_valid_apartment_record_passes_contract():
    checked = RawApartmentSchema.validate(valid_frame())
    assert len(checked) == 1


def test_negative_price_is_rejected_by_contract():
    frame = valid_frame()
    frame.loc[0, "price"] = -100
    with pytest.raises(Exception):
        RawApartmentSchema.validate(frame)


def test_floor_above_building_height_is_rejected_by_contract():
    frame = valid_frame()
    frame.loc[0, "floor"] = 10
    with pytest.raises(Exception):
        RawApartmentSchema.validate(frame)
