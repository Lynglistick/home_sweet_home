import numpy as np
import pandas as pd


def generate_demo_data(n_samples: int = 1500, random_state: int = 42) -> pd.DataFrame:
    """Создает синтетический учебный датасет. Не отражает реальный рынок."""
    rng = np.random.default_rng(random_state)
    districts = np.array(["central", "north", "south", "west", "east"])
    area = rng.uniform(20, 140, n_samples)
    rooms = np.clip(np.round(area / 32 + rng.normal(0, 0.6, n_samples)), 1, 5).astype(int)
    floors_total = rng.integers(5, 26, n_samples)
    floor = np.array([rng.integers(1, int(f) + 1) for f in floors_total])
    kitchen = np.minimum(rng.uniform(5, 22, n_samples), area * 0.35)
    metro = rng.integers(1, 50, n_samples)
    year = rng.integers(1960, 2025, n_samples)
    district = rng.choice(districts, n_samples)

    district_factor = pd.Series(district).map({
        "central": 1.45, "north": 1.05, "south": 0.95, "west": 1.12, "east": 0.90
    }).to_numpy()
    floor_factor = np.where(floor == 1, 0.96, np.where(floor == floors_total, 0.98, 1.02))
    new_building_factor = 1 + np.clip((year - 1980) / 200, -0.1, 0.25)
    metro_factor = np.maximum(0.75, 1.12 - metro * 0.007)
    noise = rng.normal(0, 650_000, n_samples)

    price = (
        area * 180_000 * district_factor * floor_factor
        * new_building_factor * metro_factor
        + rooms * 150_000 + kitchen * 25_000 + noise
    )
    price = np.maximum(price, 1_000_000)

    return pd.DataFrame({
        "area_total": area.round(2),
        "rooms": rooms,
        "floor": floor,
        "floors_total": floors_total,
        "kitchen_area": kitchen.round(2),
        "metro_minutes": metro,
        "building_year": year,
        "district": district,
        "price": price.round(0),
    })
