"""Central configuration and immutable system constants for sigortafiyatlandırma."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DATA_RAW_DIR = DATA_DIR / "raw"
DATA_PROCESSED_DIR = DATA_DIR / "processed"
SQL_DIR = PROJECT_ROOT / "sql"
REPORTS_DIR = PROJECT_ROOT / "reports"
MODELS_DIR = PROJECT_ROOT / "models"
FIGURES_DIR = REPORTS_DIR / "figures"
BI_DIR = PROJECT_ROOT / "bi"
BI_SCREENSHOTS_DIR = BI_DIR / "screenshots"
BI_EXPORT_DIR = DATA_PROCESSED_DIR / "bi_export"
DEFAULT_SQLITE_PATH = DATA_PROCESSED_DIR / "insurance_dw.sqlite"
MODELING_DATASET_PATH = DATA_PROCESSED_DIR / "modeling_dataset.parquet"

# Modeling features (strictly pre-claim underwriting features)
NUMERIC_FEATURES: list[str] = ["veh_power", "veh_age", "driv_age", "bonus_malus", "density"]
CATEGORICAL_FEATURES: list[str] = ["area_code", "veh_brand", "veh_gas", "region_code"]
FEATURE_COLUMNS: list[str] = NUMERIC_FEATURES + CATEGORICAL_FEATURES

# Immutable domain constants (see CONST.md)
EXPOSURE_CAP: float = 1.0
CLAIM_NB_CAP: int = 4
SYNTHETIC_DEFAULT_N: int = 5000
RANDOM_SEED: int = 42
OPENML_FREQ_ID: int = 41214
OPENML_SEV_ID: int = 41215
LARGE_LOSS_CAP: float = 50_000.0
TWEEDIE_POWER: float = 1.5
PSI_AMBER_THRESHOLD: float = 0.10
PSI_RED_THRESHOLD: float = 0.25
DEFAULT_PRICE_ELASTICITY: float = -0.35

# French INSEE region codes used in freMTPL2
REGION_NAME_MAP: dict[str, str] = {
    "R11": "Île-de-France",
    "R21": "Champagne-Ardenne",
    "R22": "Picardie",
    "R23": "Haute-Normandie",
    "R24": "Centre-Val de Loire",
    "R25": "Basse-Normandie",
    "R26": "Bourgogne",
    "R31": "Nord-Pas-de-Calais",
    "R41": "Lorraine",
    "R42": "Alsace",
    "R43": "Franche-Comté",
    "R52": "Pays de la Loire",
    "R53": "Bretagne",
    "R54": "Poitou-Charentes",
    "R72": "Aquitaine",
    "R73": "Midi-Pyrénées",
    "R74": "Limousin",
    "R82": "Rhône-Alpes",
    "R83": "Auvergne",
    "R91": "Languedoc-Roussillon",
    "R93": "Provence-Alpes-Côte d'Azur",
    "R94": "Corse",
}


def get_database_url() -> str:
    """Return configured DATABASE_URL or automatic SQLite fallback URI."""
    load_dotenv(PROJECT_ROOT / ".env")
    env_url = os.getenv("DATABASE_URL", "").strip()
    if env_url:
        return env_url
    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"
