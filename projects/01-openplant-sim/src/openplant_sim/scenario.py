"""Typed loading and validation for OpenPlant simulator scenarios."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

SLUG_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SIGNAL_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")


class ScenarioError(Exception):
    """Raised when a scenario cannot be read or does not meet its schema."""


class ScenarioModel(BaseModel):
    """Base model which rejects unknown scenario keys."""

    model_config = ConfigDict(extra="forbid")


class FixedDistribution(ScenarioModel):
    dist: Literal["fixed"]
    value_s: float = Field(gt=0)


class NormalDistribution(ScenarioModel):
    dist: Literal["normal"]
    mean_s: float = Field(gt=0)
    std_s: float = Field(ge=0)


class LognormalDistribution(ScenarioModel):
    dist: Literal["lognormal"]
    mean_s: float = Field(gt=0)
    std_s: float = Field(ge=0)


class UniformDistribution(ScenarioModel):
    dist: Literal["uniform"]
    min_s: float = Field(ge=0)
    max_s: float

    @field_validator("max_s")
    @classmethod
    def max_must_exceed_min(cls, value: float, info: object) -> float:
        data = getattr(info, "data", {})
        minimum = data.get("min_s")
        if minimum is not None and value <= minimum:
            raise ValueError("must be greater than min_s")
        return value


class ExponentialDistribution(ScenarioModel):
    dist: Literal["exponential"]
    mean_s: float = Field(gt=0)


type Distribution = Annotated[
    FixedDistribution
    | NormalDistribution
    | LognormalDistribution
    | UniformDistribution
    | ExponentialDistribution,
    Field(discriminator="dist"),
]


class Source(ScenarioModel):
    interarrival_s: float | None = Field(default=None, gt=0)


class Signal(ScenarioModel):
    name: str
    unit: str
    nominal: float
    noise_std: float = Field(ge=0)

    @field_validator("name")
    @classmethod
    def validate_signal_name(cls, value: str) -> str:
        if not SIGNAL_PATTERN.fullmatch(value):
            raise ValueError("must match ^[a-z][a-z0-9_]*$")
        return value


class Breakdowns(ScenarioModel):
    mtbf_s: float = Field(gt=0)
    mttr: Distribution


class Microstops(ScenarioModel):
    probability_per_cycle: float = Field(ge=0, le=1)
    duration_s: Distribution


class Cell(ScenarioModel):
    id: str
    ideal_cycle_time_s: float = Field(gt=0)
    cycle_time: Distribution
    scrap_probability: float = Field(ge=0, le=1)
    breakdowns: Breakdowns | None = None
    microstops: Microstops | None = None
    buffer_out_capacity: int = Field(ge=1)
    signals: list[Signal]

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str) -> str:
        return _validate_slug(value)

    @field_validator("signals")
    @classmethod
    def signal_names_must_be_unique(cls, value: list[Signal]) -> list[Signal]:
        if len({signal.name for signal in value}) != len(value):
            raise ValueError("signal names must be unique within a cell")
        return value


class _FaultBase(ScenarioModel):
    at_s: float = Field(ge=0)
    cell: str
    duration_s: float = Field(gt=0)


class BreakdownFault(_FaultBase):
    type: Literal["breakdown"]


class JamFault(_FaultBase):
    type: Literal["jam"]


class SlowdownParams(ScenarioModel):
    factor: float = Field(gt=1)


class SlowdownFault(_FaultBase):
    type: Literal["slowdown"]
    params: SlowdownParams


class ScrapSurgeParams(ScenarioModel):
    probability: float = Field(ge=0, le=1)


class ScrapSurgeFault(_FaultBase):
    type: Literal["scrap_surge"]
    params: ScrapSurgeParams


class SensorParams(ScenarioModel):
    signal: str


class SensorDriftParams(SensorParams):
    rate_per_s: float = Field(gt=0)


class SensorDriftFault(_FaultBase):
    type: Literal["sensor_drift"]
    params: SensorDriftParams


class StuckSensorFault(_FaultBase):
    type: Literal["stuck_sensor"]
    params: SensorParams


class SpikeParams(SensorParams):
    magnitude: float = Field(gt=0)
    probability: float = Field(ge=0, le=1)


class SpikeFault(_FaultBase):
    type: Literal["spike"]
    params: SpikeParams


class SensorDropoutFault(_FaultBase):
    type: Literal["sensor_dropout"]
    params: SensorParams


type Fault = Annotated[
    BreakdownFault
    | JamFault
    | SlowdownFault
    | ScrapSurgeFault
    | SensorDriftFault
    | StuckSensorFault
    | SpikeFault
    | SensorDropoutFault,
    Field(discriminator="type"),
]


class Scenario(ScenarioModel):
    schema_version: Literal[1]
    scenario: str
    seed: int
    start_time: datetime | None = None
    speed: float = Field(default=1, ge=0)
    duration_s: float | None = Field(default=None, gt=0)
    telemetry_interval_s: float = Field(gt=0)
    site: str
    area: str
    line: str
    source: Source
    cells: list[Cell] = Field(min_length=1)
    faults: list[Fault] = Field(default_factory=list)

    @field_validator("scenario", "site", "area", "line")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        return _validate_slug(value)

    @field_validator("start_time")
    @classmethod
    def require_aware_datetime(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("must be timezone-aware")
        return value

    @field_validator("cells")
    @classmethod
    def cell_ids_must_be_unique(cls, value: list[Cell]) -> list[Cell]:
        if len({cell.id for cell in value}) != len(value):
            raise ValueError("cell ids must be unique")
        return value

    @model_validator(mode="after")
    def faults_must_reference_known_targets(self) -> Scenario:
        signals = {
            cell.id: {signal.name for signal in cell.signals} for cell in self.cells
        }
        errors: list[str] = []
        for index, fault in enumerate(self.faults):
            if fault.cell not in signals:
                errors.append(
                    f"faults.{index}.cell: must name an existing cell (got {fault.cell})"
                )
                continue
            params = getattr(fault, "params", None)
            signal = getattr(params, "signal", None)
            if signal is not None and signal not in signals[fault.cell]:
                errors.append(
                    f"faults.{index}.params.signal: must name a signal of the cell "
                    f"(got {signal})"
                )
        if errors:
            raise ValueError("\n".join(errors))
        return self


def _validate_slug(value: str) -> str:
    if not SLUG_PATTERN.fullmatch(value):
        raise ValueError("must match ^[a-z0-9]+(-[a-z0-9]+)*$")
    return value


def load_scenario(source: str | Path, env: Mapping[str, str] | None = None) -> Scenario:
    """Load one YAML scenario and apply the supported environment overrides."""

    path = _resolve_source(source, env)
    try:
        with path.open(encoding="utf-8") as scenario_file:
            payload = yaml.safe_load(scenario_file)
    except FileNotFoundError as error:
        raise ScenarioError(f"{path}: file not found") from error
    except yaml.YAMLError as error:
        raise ScenarioError(str(error)) from error

    if not isinstance(payload, dict):
        raise ScenarioError("scenario: must be a YAML mapping")

    try:
        _apply_overrides(payload, env)
        return Scenario.model_validate(payload)
    except ValidationError as error:
        raise ScenarioError(_format_validation_errors(error)) from error


def _resolve_source(source: str | Path, env: Mapping[str, str] | None) -> Path:
    candidate = Path(source)
    if candidate.suffix == ".yaml":
        return candidate
    environment = os.environ if env is None else env
    return Path(environment.get("SIM_SCENARIOS_DIR", "scenarios")) / f"{source}.yaml"


def _apply_overrides(
    payload: dict[object, object], env: Mapping[str, str] | None
) -> None:
    environment = os.environ if env is None else env
    for variable, field, converter in (
        ("SIM_SEED", "seed", int),
        ("SIM_SPEED", "speed", float),
        ("SIM_DURATION_S", "duration_s", float),
    ):
        if variable not in environment:
            continue
        raw_value = environment[variable]
        if variable == "SIM_DURATION_S" and raw_value == "":
            payload[field] = None
            continue
        try:
            payload[field] = converter(raw_value)
        except ValueError as error:
            raise ScenarioError(
                f"{variable}: must be a {converter.__name__}"
            ) from error


def _format_validation_errors(error: ValidationError) -> str:
    lines: list[str] = []
    for detail in error.errors(include_input=False):
        location = ".".join(str(part) for part in detail["loc"])
        message = detail["msg"].removeprefix("Value error, ")
        lines.append(f"{location}: {message}" if location else message)
    return "\n".join(lines)
