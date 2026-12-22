from __future__ import annotations

import copy
import os
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULTS = Path(__file__).with_name("defaults.yaml")


class _Section(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AoiConfig(_Section):
    max_area_km2: float
    buffer_km: float


class RiverConfig(_Section):
    grid_step_deg: float
    search_year_offset: int
    near_peak_ratio: float
    min_mean_discharge: float
    snap_km: float


class ClimatologyConfig(_Section):
    start_year: int
    model: str
    min_days_per_year: int
    min_years: int
    return_periods: list[int]
    bootstrap: int
    max_abs_shape: float


class ForecastConfig(_Section):
    days: int
    history_days: int


class ScenarioConfig(_Section):
    design_return_periods: list[int]


class TerrainConfig(_Section):
    resolution_m: float
    burn_depth_m: float
    channel_threshold_km2: float
    reference: Literal["main_stem", "all_channels"]
    water_level_window_m: float


class RatingConfig(_Section):
    max_stage_m: float
    step_m: float
    manning_n: float
    min_slope: float
    bathymetry_correction: bool


class InundationConfig(_Section):
    depth_classes: list[float]
    min_depth_m: float
    min_patch_cells: int
    simplify_m: float
    band_step_m: float


class ExposureConfig(_Section):
    point_buffer_m: float
    min_depth_m: float
    building_occupancy: float
    population_year: int
    population_dataset: str
    population_max_download_mb: int
    facilities: dict[str, list[str]]


class AccessConfig(_Section):
    h3_resolution: int
    blocked_depth_m: float
    sample_spacing_m: float
    slower_factor: float
    max_snap_m: float
    bridges_passable: bool
    default_speed_kph: dict[str, float]


class ConfidenceConfig(_Section):
    dem_vertical_error_m: float
    high_score: int
    medium_score: int


class WarningsConfig(_Section):
    languages: list[str]


class SourcesConfig(_Section):
    glofas_url: str
    geocoding_url: str
    dem_url: str
    worldpop_url: str
    overpass_urls: list[str]
    overpass_timeout_s: int
    stac_url: str


class ModelConfig(_Section):
    aoi: AoiConfig
    river: RiverConfig
    climatology: ClimatologyConfig
    forecast: ForecastConfig
    scenarios: ScenarioConfig
    terrain: TerrainConfig
    rating: RatingConfig
    inundation: InundationConfig
    exposure: ExposureConfig
    access: AccessConfig
    confidence: ConfidenceConfig
    warnings: WarningsConfig
    sources: SourcesConfig
    cache_ttl_hours: dict[str, float]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FLOODLENS_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///data/floodlens.db"
    redis_url: str = "redis://localhost:6379/0"
    queue: Literal["inline", "redis"] = "inline"
    data_dir: Path = Path("data")
    config: Path | None = None
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    user_agent: str = "FloodLens/1.0 (open-source flood screening tool)"
    public_url: str = "http://localhost:8080"
    telegram_bot_token: str = ""
    allow_private_webhooks: bool = False
    max_active_runs: int = 4
    scheduler_poll_seconds: int = 300
    offline: bool = False
    today: date | None = None

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def runs_dir(self) -> Path:
        return self.data_dir / "runs"


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load_config(path: Path | None = None, overrides: dict[str, Any] | None = None) -> ModelConfig:
    data = yaml.safe_load(DEFAULTS.read_text(encoding="utf-8"))
    if path:
        data = _merge(data, yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {})
    if overrides:
        data = _merge(data, overrides)
    return ModelConfig.model_validate(data)


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_config() -> ModelConfig:
    env = os.environ.get("FLOODLENS_CONFIG")
    return load_config(Path(env) if env else get_settings().config)
