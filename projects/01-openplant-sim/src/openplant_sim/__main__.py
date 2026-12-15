import argparse
import os
import sys

from openplant_sim import __version__
from openplant_sim.scenario import ScenarioError, load_scenario


def main() -> None:
    parser = argparse.ArgumentParser(prog="openplant-sim")
    parser.add_argument(
        "--version",
        action="version",
        version=f"openplant-sim {__version__}",
    )
    parser.parse_args()

    source = os.environ.get("SIM_SCENARIO", "bottling")
    try:
        scenario = load_scenario(source)
    except ScenarioError as error:
        print(f"error: invalid scenario {source}", file=sys.stderr)
        print(error, file=sys.stderr)
        raise SystemExit(2) from error

    print(
        f"loaded scenario {scenario.scenario}: {len(scenario.cells)} cells, "
        f"line openplant/{scenario.site}/{scenario.area}/{scenario.line}"
    )
    print(f"openplant-sim {__version__}: simulator not implemented yet (T2-T7)")


if __name__ == "__main__":
    main()
