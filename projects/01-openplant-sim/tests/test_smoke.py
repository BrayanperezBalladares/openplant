import importlib.metadata
import sys

import pytest

from openplant_sim import __version__
from openplant_sim.__main__ import main


def test_package_version_matches_installed_distribution() -> None:
    assert __version__ == importlib.metadata.version("openplant-sim")


def test_module_version_command(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["openplant-sim", "--version"])

    with pytest.raises(SystemExit) as exc:
        main()

    assert exc.value.code == 0
    assert capsys.readouterr().out == "openplant-sim 0.1.0\n"


def test_default_command(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["openplant-sim"])

    main()
    captured = capsys.readouterr()
    assert captured.out == (
        "loaded scenario bottling: 5 cells, line openplant/demo-site/bottling/line1\n"
        "openplant-sim 0.1.0: simulator not implemented yet (T2-T7)\n"
    )


def test_default_command_reports_invalid_scenario_without_traceback(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["openplant-sim"])
    monkeypatch.setenv("SIM_SCENARIOS_DIR", "missing")

    with pytest.raises(SystemExit) as exc:
        main()

    captured = capsys.readouterr()
    assert exc.value.code == 2
    assert "error: invalid scenario bottling" in captured.err
    assert "Traceback" not in captured.err


def test_console_entry_point_targets_module_main() -> None:
    entries = importlib.metadata.distribution("openplant-sim").entry_points
    entry = next(
        ep
        for ep in entries
        if ep.group == "console_scripts" and ep.name == "openplant-sim"
    )
    assert entry.value == "openplant_sim.__main__:main"
