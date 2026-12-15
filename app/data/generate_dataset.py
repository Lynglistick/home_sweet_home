"""Generate a reproducible synthetic apartment-listings CSV for coursework."""

from pathlib import Path

import numpy as np
import pandas as pd

from app.core.config import PROJECT_ROOT

OUTPUT_PATH = PROJECT_ROOT / "data" / "raw" / "apartments.csv"


def generate_apartment_data(n_samples: int = 2_000, random_state: int = 42) -> pd.DataFrame:
    """Create an educational dataset; values are not real market observations."""
    rng = np.random.default_rng(random_state)
    districts = np.array(["central", "north", "south", "west", "east"])

    area = rng.uniform(20, 140, n_samples)
    rooms = np.clip(np.round(area / 32 + rng.normal(0, 0.6, n_samples)), 1, 5).astype(int)
    floors_total = rng.integers(5, 26, n_samples)
    floor = np.array([rng.integers(1, int(total) + 1) for total in floors_total])
    kitchen_area = np.minimum(rng.uniform(5, 22, n_samples), area * 0.35)
    metro_minutes = rng.integers(1, 50, n_samples)
    building_year = rng.integers(1960, 2025, n_samples)
    district = rng.choice(districts, n_samples)
    listing_dates = pd.Timestamp("2021-01-01") + pd.to_timedelta(
        rng.integers(0, 1_826, n_samples), unit="D"
    )

    district_factor = pd.Series(district).map(
        {"central": 1.45, "north": 1.05, "south": 0.95, "west": 1.12, "east": 0.90}
    ).to_numpy()
    floor_factor = np.where(floor == 1, 0.96, np.where(floor == floors_total, 0.98, 1.02))
    building_factor = 1 + np.clip((building_year - 1980) / 200, -0.1, 0.25)
    metro_factor = np.maximum(0.75, 1.12 - metro_minutes * 0.007)
    noise = rng.normal(0, 650_000, n_samples)

    price = (
        area * 180_000 * district_factor * floor_factor * building_factor * metro_factor
        + rooms * 150_000
        + kitchen_area * 25_000
        + noise
    )
    price = np.maximum(price, 1_000_000)

    frame = pd.DataFrame(
        {
            "listing_id": [f"APT_{index:06d}" for index in range(1, n_samples + 1)],
            "listing_date": pd.to_datetime(listing_dates),
            "area_total": area.round(2),
            "rooms": rooms,
            "floor": floor,
            "floors_total": floors_total,
            "kitchen_area": kitchen_area.round(2),
            "metro_minutes": metro_minutes,
            "building_year": building_year,
            "district": district,
            "price": price.round(0),
        }
    )

    # Add a small number of missing feature values to exercise imputation.
    for column in ("kitchen_area", "metro_minutes"):
        missing_indices = rng.choice(frame.index, size=max(1, n_samples // 100), replace=False)
        frame.loc[missing_indices, column] = np.nan

    return frame.sort_values("listing_date").reset_index(drop=True)


def main() -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    dataset = generate_apartment_data()
    dataset.to_csv(OUTPUT_PATH, index=False, date_format="%Y-%m-%d")
    print(f"Создано {len(dataset)} строк: {OUTPUT_PATH}")
    print("ВНИМАНИЕ: данные синтетические и не описывают реальный рынок недвижимости.")


if __name__ == "__main__":
    main()
