from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

import pytest
import yaml

from openplant_sim.scenario import ScenarioError, load_scenario


def write_yaml(tmp_path: Path, content: str, name: str = "scenario") -> Path:
    path = tmp_path / f"{name}.yaml"
    path.write_text(content, encoding="utf-8")
    return path


def scenario_yaml(*, cell: str = "", faults: str = "") -> str:
    return f"""\
schema_version: 1
scenario: test-line
seed: 42
telemetry_interval_s: 5
site: demo-site
area: test-area
line: line1
source: {{interarrival_s: 1}}
cells:
  - id: machine
    ideal_cycle_time_s: 1
    cycle_time: {{dist: fixed, value_s: 1}}
    scrap_probability: 0.1
    buffer_out_capacity: 1
    signals:
      - {{name: temperature_c, unit: degC, nominal: 20, noise_std: 0}}
{cell or "faults: []"}
{faults}
"""


def test_loads_scenario_with_defaults(tmp_path: Path) -> None:
    scenario = load_scenario(write_yaml(tmp_path, scenario_yaml()))

    assert scenario.start_time is None
    assert scenario.speed == 1
    assert scenario.duration_s is None
    assert scenario.cells[0].id == "machine"


@pytest.mark.parametrize(
    ("replacement", "expected"),
    [
        ("start_time: '2026-01-05T06:00:00Z'", "2026-01-05T06:00:00+00:00"),
        ("start_time: null", None),
    ],
)
def test_accepts_aware_or_null_start_time(
    tmp_path: Path, replacement: str, expected: str | None
) -> None:
    content = scenario_yaml().replace("seed: 42", f"seed: 42\n{replacement}")
    scenario = load_scenario(write_yaml(tmp_path, content))

    if expected is None:
        assert scenario.start_time is None
    else:
        assert scenario.start_time is not None
        assert scenario.start_time.isoformat() == expected


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("cells.0.id", None),
        ("cells.0.scrap_probability", 1.5),
        ("line", "Line_1"),
        ("start_time", "2026-01-05T06:00:00"),
    ],
)
def test_validation_errors_name_the_invalid_field(
    tmp_path: Path, field: str, value: object
) -> None:
    data = yaml.safe_load(scenario_yaml())
    if field == "cells.0.id":
        del data["cells"][0]["id"]
    elif field == "cells.0.scrap_probability":
        data["cells"][0]["scrap_probability"] = value
    else:
        data[field] = value

    with pytest.raises(ScenarioError) as exc:
        load_scenario(write_yaml(tmp_path, yaml.safe_dump(data)))
    assert str(exc.value).startswith(f"{field}:")


def test_invalid_cell_does_not_cause_cascading_fault_error(tmp_path: Path) -> None:
    data = yaml.safe_load(scenario_yaml())
    data["cells"][0]["scrap_probability"] = 1.5
    data["faults"] = [
        {"type": "breakdown", "at_s": 0, "cell": "machine", "duration_s": 1}
    ]
    with pytest.raises(ScenarioError) as exc:
        load_scenario(write_yaml(tmp_path, yaml.safe_dump(data)))
    assert len(str(exc.value).splitlines()) == 1
    assert str(exc.value).startswith("cells.0.scrap_probability:")


@pytest.mark.parametrize(
    ("fault", "expected"),
    [
        (
            {"type": "breakdown", "at_s": 0, "cell": "nope", "duration_s": 1},
            "faults.2.cell: must name an existing cell (got nope)",
        ),
        (
            {
                "type": "sensor_dropout",
                "at_s": 0,
                "cell": "machine",
                "duration_s": 1,
                "params": {"signal": "nope"},
            },
            "faults.2.params.signal: must name a signal of the cell (got nope)",
        ),
    ],
)
def test_cross_reference_errors_start_with_dotted_path(
    tmp_path: Path, fault: dict[str, object], expected: str
) -> None:
    data = yaml.safe_load(scenario_yaml())
    good = {"type": "breakdown", "at_s": 0, "cell": "machine", "duration_s": 1}
    data["faults"] = [good, good, fault]
    with pytest.raises(ScenarioError) as exc:
        load_scenario(write_yaml(tmp_path, yaml.safe_dump(data)))
    assert str(exc.value).startswith(expected)


@pytest.mark.parametrize(
    "distribution",
    [
        "{dist: fixed, value_s: 1}",
        "{dist: normal, mean_s: 1, std_s: 0}",
        "{dist: lognormal, mean_s: 1, std_s: 0.1}",
        "{dist: uniform, min_s: 0, max_s: 1}",
        "{dist: exponential, mean_s: 1}",
    ],
)
def test_accepts_each_distribution(tmp_path: Path, distribution: str) -> None:
    content = scenario_yaml().replace("{dist: fixed, value_s: 1}", distribution)
    assert load_scenario(write_yaml(tmp_path, content)).cells[0].cycle_time.dist


@pytest.mark.parametrize(
    "distribution",
    [
        "{dist: fixed, value_s: 0}",
        "{dist: normal, mean_s: 0, std_s: 0}",
        "{dist: lognormal, mean_s: 1, std_s: -1}",
        "{dist: uniform, min_s: 1, max_s: 1}",
        "{dist: exponential, mean_s: 0}",
    ],
)
def test_rejects_invalid_distribution(tmp_path: Path, distribution: str) -> None:
    content = scenario_yaml().replace("{dist: fixed, value_s: 1}", distribution)
    with pytest.raises(ScenarioError, match="cells.0.cycle_time"):
        load_scenario(write_yaml(tmp_path, content))


@pytest.mark.parametrize(
    "fault",
    [
        "{at_s: 0, cell: machine, type: breakdown, duration_s: 1}",
        "{at_s: 0, cell: machine, type: jam, duration_s: 1}",
        "{at_s: 0, cell: machine, type: slowdown, duration_s: 1, params: {factor: 2}}",
        "{at_s: 0, cell: machine, type: scrap_surge, duration_s: 1, params: {probability: 0.5}}",
        "{at_s: 0, cell: machine, type: sensor_drift, duration_s: 1, params: {signal: temperature_c, rate_per_s: 1}}",
        "{at_s: 0, cell: machine, type: stuck_sensor, duration_s: 1, params: {signal: temperature_c}}",
        "{at_s: 0, cell: machine, type: spike, duration_s: 1, params: {signal: temperature_c, magnitude: 1, probability: 0.5}}",
        "{at_s: 0, cell: machine, type: sensor_dropout, duration_s: 1, params: {signal: temperature_c}}",
    ],
)
def test_accepts_each_fault_type(tmp_path: Path, fault: str) -> None:
    content = scenario_yaml(faults=f"faults:\n  - {fault}")
    assert len(load_scenario(write_yaml(tmp_path, content)).faults) == 1


@pytest.mark.parametrize(
    "fault",
    [
        "{at_s: 0, cell: machine, type: breakdown, duration_s: 0}",
        "{at_s: 0, cell: machine, type: jam, duration_s: 0}",
        "{at_s: 0, cell: machine, type: slowdown, duration_s: 1, params: {factor: 1}}",
        "{at_s: 0, cell: machine, type: scrap_surge, duration_s: 1, params: {probability: 2}}",
        "{at_s: 0, cell: machine, type: sensor_drift, duration_s: 1, params: {signal: temperature_c, rate_per_s: 0}}",
        "{at_s: 0, cell: machine, type: stuck_sensor, duration_s: 1, params: {signal: absent}}",
        "{at_s: 0, cell: machine, type: spike, duration_s: 1, params: {signal: temperature_c, magnitude: 0, probability: 0.5}}",
        "{at_s: 0, cell: machine, type: sensor_dropout, duration_s: 1, params: {signal: absent}}",
    ],
)
def test_rejects_invalid_fault_type(tmp_path: Path, fault: str) -> None:
    content = scenario_yaml(faults=f"faults:\n  - {fault}")
    with pytest.raises(ScenarioError, match="faults.0"):
        load_scenario(write_yaml(tmp_path, content))


def test_rejects_unknown_fault_cell_and_duplicate_names(tmp_path: Path) -> None:
    content = scenario_yaml(
        cell="""    signals:
      - {name: temperature_c, unit: degC, nominal: 20, noise_std: 0}
      - {name: temperature_c, unit: degC, nominal: 21, noise_std: 0}
faults:
  - {at_s: 0, cell: missing, type: breakdown, duration_s: 1}"""
    )
    with pytest.raises(ScenarioError, match="cells"):
        load_scenario(write_yaml(tmp_path, content))


def test_environment_overrides_and_named_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scenarios = tmp_path / "scenarios"
    scenarios.mkdir()
    write_yaml(scenarios, scenario_yaml(), "bottling")
    monkeypatch.setenv("SIM_SCENARIOS_DIR", str(scenarios))

    scenario = load_scenario(
        "bottling", {"SIM_SEED": "7", "SIM_SPEED": "0", "SIM_DURATION_S": "28800"}
    )
    continuous = load_scenario("bottling", {"SIM_DURATION_S": ""})

    assert (scenario.seed, scenario.speed, scenario.duration_s) == (7, 0, 28800)
    assert continuous.duration_s is None


def test_invalid_environment_override_and_invalid_yaml_are_scenario_errors(
    tmp_path: Path,
) -> None:
    path = write_yaml(tmp_path, scenario_yaml())
    with pytest.raises(ScenarioError, match="SIM_SPEED"):
        load_scenario(path, {"SIM_SPEED": "fast"})
    with pytest.raises(ScenarioError):
        load_scenario(write_yaml(tmp_path, "cells: [", "invalid"))


def test_missing_file_is_a_scenario_error(tmp_path: Path) -> None:
    with pytest.raises(ScenarioError, match="not found"):
        load_scenario(tmp_path / "missing.yaml")


def test_environment_mapping_is_not_mutated(tmp_path: Path) -> None:
    env: Mapping[str, str] = {"SIM_SEED": "5"}
    load_scenario(write_yaml(tmp_path, scenario_yaml()), env)
    assert env == {"SIM_SEED": "5"}
