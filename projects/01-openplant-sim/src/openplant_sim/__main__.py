import argparse

from openplant_sim import __version__


def main() -> None:
    parser = argparse.ArgumentParser(prog="openplant-sim")
    parser.add_argument(
        "--version",
        action="version",
        version=f"openplant-sim {__version__}",
    )
    parser.parse_args()

    print(f"openplant-sim {__version__}: simulator not implemented yet (T2-T7)")


if __name__ == "__main__":
    main()
