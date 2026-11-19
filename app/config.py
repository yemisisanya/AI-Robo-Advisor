"""Central configuration.

Every modelling assumption lives here so it can be changed in one place (for example once the
professor confirms the open questions). Values can be overridden with environment variables
prefixed ``ROBO_``; see ``.env.example``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _env_float(name: str, default: float) -> float:
    value = os.getenv(name)
    return float(value) if value not in (None, "") else default


def _env_str(name: str, default: str) -> str:
    value = os.getenv(name)
    return value if value not in (None, "") else default


@dataclass(frozen=True)
class Settings:
    # ---- Data -------------------------------------------------------------------------------
    data_dir: Path = field(default_factory=lambda: Path(_env_str("ROBO_DATA_DIR", str(REPO_ROOT / "data"))))
    content_dir: Path = field(default_factory=lambda: REPO_ROOT / "content" / "learn")

    # ---- CAPM ---------------------------------------------------------------------------------
    # Market proxy used to estimate each fund's beta.
    market_proxy: str = field(default_factory=lambda: _env_str("ROBO_MARKET_PROXY", "XAW.TO"))
    # Risk-free rate: 3-month Government of Canada T-bill yield (Bank of Canada series V122531,
    # monthly, last Wednesday of the month), as the professor asked for a short-term interest rate.
    risk_free_file: str = field(default_factory=lambda: _env_str("ROBO_RISK_FREE_FILE", "boc_tbill_3m_V122531.csv"))
    # Which T-bill value goes into CAPM: 'latest' (the yield at the estimation date, forward-looking)
    # or 'average' (mean over the estimation window).
    risk_free_basis: str = field(default_factory=lambda: _env_str("ROBO_RISK_FREE_BASIS", "latest"))
    # Scenario (a) "long_run": long-run equity market premium over T-bills (annual). Scenario (b)
    # "historical" measures the premium in the data instead (about 9% over these five years).
    market_premium: float = field(default_factory=lambda: _env_float("ROBO_MARKET_PREMIUM", 0.05))
    default_scenario: str = field(default_factory=lambda: _env_str("ROBO_SCENARIO", "long_run"))
    # Weight on each fund's historical mean return (0 = pure CAPM, 1 = pure history).
    history_blend: float = field(default_factory=lambda: _env_float("ROBO_HISTORY_BLEND", 0.0))

    # ---- Estimation ---------------------------------------------------------------------------
    min_common_months: int = 36  # shortest shared window allowed for a basket
    short_history_months: int = 48  # below this a fund gets a "short history" warning
    lookalike_correlation: float = 0.98  # funds this correlated are treated as the same exposure
    psd_tolerance: float = 1e-10  # smallest eigenvalue allowed (negative side) for a valid matrix

    # ---- Simulation ---------------------------------------------------------------------------
    simulation_paths: int = 10_000
    simulation_seed: int = 42

    # ---- API ----------------------------------------------------------------------------------
    # If set, every request must send the header ``X-API-Key`` with this value.
    api_key: str = field(default_factory=lambda: _env_str("ROBO_API_KEY", ""))
    cors_origins: str = field(default_factory=lambda: _env_str("ROBO_CORS_ORIGINS", "*"))


settings = Settings()
