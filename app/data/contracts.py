"""Pandera contract for raw apartment listings."""

import pandera as pa
from pandera import Check, Column, DataFrameSchema

DISTRICTS = ["central", "north", "south", "west", "east"]

RawApartmentSchema = DataFrameSchema(
    {
        "listing_id": Column(str, Check.str_matches(r"^APT_\d{6}$"), nullable=False),
        "listing_date": Column(pa.DateTime, nullable=False),
        "area_total": Column(float, Check.in_range(10.0, 500.0), nullable=False),
        "rooms": Column(int, Check.in_range(1, 10), nullable=False),
        "floor": Column(int, Check.greater_than_or_equal_to(1), nullable=False),
        "floors_total": Column(int, Check.in_range(1, 100), nullable=False),
        "kitchen_area": Column(float, Check.greater_than(0.0), nullable=True),
        "metro_minutes": Column(float, Check.in_range(0.0, 180.0), nullable=True),
        "building_year": Column(int, Check.in_range(1800, 2100), nullable=False),
        "district": Column(str, Check.isin(DISTRICTS), nullable=False),
        "price": Column(float, Check.greater_than(0.0), nullable=False),
    },
    checks=[
        Check(lambda frame: (frame["floor"] <= frame["floors_total"]).all(), error="floor > floors_total"),
        Check(lambda frame: (frame["kitchen_area"].isna() | (frame["kitchen_area"] < frame["area_total"])).all(), error="kitchen_area >= area_total"),
    ],
    strict=True,
    coerce=True,
)
