"""Data loading utilities for OpenML freMTPL2 and deterministic synthetic fallback."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.config import DATA_RAW_DIR, RANDOM_SEED, REGION_NAME_MAP, SYNTHETIC_DEFAULT_N

FREQ_REQUIRED_COLUMNS = [
    "IDpol",
    "ClaimNb",
    "Exposure",
    "Area",
    "VehPower",
    "VehAge",
    "DrivAge",
    "BonusMalus",
    "VehBrand",
    "VehGas",
    "Density",
    "Region",
]
SEV_REQUIRED_COLUMNS = ["IDpol", "ClaimAmount"]


def _strip_quotes_series(series: pd.Series) -> pd.Series:
    """Strip OpenML ARFF surrounding quotes and whitespace from string/category series."""
    return series.astype(str).str.strip().str.strip("'\"")


def _clean_raw_strings(df: pd.DataFrame, cat_cols: list[str]) -> pd.DataFrame:
    out = df.copy()
    for col in cat_cols:
        if col in out.columns:
            out[col] = _strip_quotes_series(out[col])
    if "IDpol" in out.columns:
        out["IDpol"] = pd.to_numeric(out["IDpol"], errors="coerce").astype("int64")
    return out


def load_fremtpl2_raw(
    raw_dir: Path = DATA_RAW_DIR,
    force_download: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load freMTPL2freq (41214) and freMTPL2sev (41215) from local parquet cache or OpenML."""
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    freq_path = raw_dir / "freMTPL2freq.parquet"
    sev_path = raw_dir / "freMTPL2sev.parquet"

    if freq_path.exists() and sev_path.exists() and not force_download:
        freq_df = pd.read_parquet(freq_path)
        sev_df = pd.read_parquet(sev_path)
        return freq_df, sev_df

    from sklearn.datasets import fetch_openml

    freq_bunch = fetch_openml(data_id=41214, as_frame=True, parser="auto")
    sev_bunch = fetch_openml(data_id=41215, as_frame=True, parser="auto")

    freq_df = _clean_raw_strings(
        freq_bunch.frame,
        cat_cols=["Area", "VehBrand", "VehGas", "Region"],
    )
    sev_df = _clean_raw_strings(sev_bunch.frame, cat_cols=[])

    # Normalize numeric columns cleanly before caching
    for col in ["ClaimNb", "VehPower", "VehAge", "DrivAge", "BonusMalus"]:
        if col in freq_df.columns:
            freq_df[col] = pd.to_numeric(freq_df[col], errors="coerce").astype("int64")
    for col in ["Exposure", "Density"]:
        if col in freq_df.columns:
            freq_df[col] = pd.to_numeric(freq_df[col], errors="coerce").astype("float64")
    if "ClaimAmount" in sev_df.columns:
        sev_df["ClaimAmount"] = pd.to_numeric(sev_df["ClaimAmount"], errors="coerce").astype("float64")

    freq_df = freq_df[FREQ_REQUIRED_COLUMNS].copy()
    sev_df = sev_df[SEV_REQUIRED_COLUMNS].copy()

    freq_df.to_parquet(freq_path, index=False)
    sev_df.to_parquet(sev_path, index=False)
    return freq_df, sev_df


def generate_synthetic_mtpl(
    n_policies: int = SYNTHETIC_DEFAULT_N,
    seed: int = RANDOM_SEED,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate deterministic synthetic freMTPL2-compatible frequency and severity tables."""
    if n_policies < 10:
        raise ValueError("n_policies must be at least 10")

    rng = np.random.default_rng(seed)
    policy_ids = np.arange(1, n_policies + 1, dtype=np.int64)

    areas = rng.choice(["A", "B", "C", "D", "E", "F"], size=n_policies, p=[0.14, 0.12, 0.28, 0.22, 0.18, 0.06])
    regions_list = list(REGION_NAME_MAP.keys())[:10]
    regions = rng.choice(regions_list, size=n_policies)

    area_density_base = {"A": 60, "B": 250, "C": 800, "D": 2200, "E": 6500, "F": 18000}
    density = np.array([area_density_base[a] for a in areas], dtype=np.float64) * rng.lognormal(0.0, 0.45, size=n_policies)
    density = np.round(np.clip(density, 1.0, 30000.0), 1)

    veh_power = rng.integers(4, 15, size=n_policies)
    veh_age = np.clip(rng.poisson(7.0, size=n_policies), 0, 30)
    driv_age = np.clip(np.round(rng.normal(45.0, 14.0, size=n_policies)), 18, 90).astype(np.int64)
    bonus_malus = np.clip(np.round(rng.gamma(shape=16.0, scale=3.8, size=n_policies)), 50, 150).astype(np.int64)
    veh_brand = rng.choice(["B1", "B2", "B3", "B4", "B5", "B6", "B10", "B11", "B12", "B13", "B14"], size=n_policies)
    veh_gas = rng.choice(["Regular", "Diesel"], size=n_policies, p=[0.52, 0.48])

    exposure = np.round(np.clip(rng.beta(a=1.8, b=1.1, size=n_policies), 0.01, 1.0), 4)

    # Risk-correlated annual claim frequency
    area_risk = np.array([{"A": 0.80, "B": 0.90, "C": 1.00, "D": 1.12, "E": 1.28, "F": 1.45}[a] for a in areas])
    age_risk = np.where(driv_age < 25, 1.45, np.where(driv_age > 65, 1.10, 0.95))
    bm_risk = bonus_malus / 60.0
    power_risk = 0.85 + 0.03 * (veh_power - 4)
    annual_rate = 0.085 * area_risk * age_risk * bm_risk * power_risk

    claim_nb = np.clip(rng.poisson(annual_rate * exposure), 0, 4).astype(np.int64)

    # Generate severity records (one row per claim -> naturally includes multi-claim policies)
    sev_rows: list[tuple[int, float]] = []
    for pid, n_claims, vp, bm, ar in zip(policy_ids, claim_nb, veh_power, bonus_malus, area_risk, strict=True):
        if n_claims > 0:
            mean_sev = 1150.0 * (0.9 + 0.04 * (vp - 4)) * (0.85 + 0.003 * bm) * (0.95 + 0.1 * ar)
            shape = 2.1
            scale = mean_sev / shape
            amounts = rng.gamma(shape=shape, scale=scale, size=int(n_claims))
            for amt in amounts:
                sev_rows.append((int(pid), round(float(amt), 2)))

    freq_df = pd.DataFrame(
        {
            "IDpol": policy_ids,
            "ClaimNb": claim_nb,
            "Exposure": exposure,
            "Area": areas,
            "VehPower": veh_power,
            "VehAge": veh_age,
            "DrivAge": driv_age,
            "BonusMalus": bonus_malus,
            "VehBrand": veh_brand,
            "VehGas": veh_gas,
            "Density": density,
            "Region": regions,
        }
    )
    sev_df = pd.DataFrame(sev_rows, columns=SEV_REQUIRED_COLUMNS)
    if sev_df.empty:
        sev_df = pd.DataFrame({"IDpol": pd.Series(dtype="int64"), "ClaimAmount": pd.Series(dtype="float64")})
    return freq_df, sev_df
