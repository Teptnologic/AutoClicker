"""CLI entry point.

Examples:
  python main.py --game digimon_up                 # auto-discover emulators, reroll on all
  python main.py --game digimon_up --serial 127.0.0.1:5555
  python main.py --game digimon_up --max-iterations 50
  python main.py --list-devices
"""

from __future__ import annotations

import argparse
import logging
import sys
import threading
from pathlib import Path

import yaml

from autoclicker.adb import Device, discover
from autoclicker.reroll import RerollBot

log = logging.getLogger("main")


def load_config(game: str) -> dict:
    path = Path("config") / f"{game}.yaml"
    if not path.exists():
        sys.exit(f"no config for game '{game}' (expected {path})")
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def check_templates(config: dict) -> None:
    """Fail fast with a full list of missing template PNGs instead of mid-run."""
    names: set[str] = set()
    for intr in config.get("interrupts", []):
        names.add(intr["template"])
    for steps in config.get("flows", {}).values():
        for step in steps:
            names.update(step.get("find", []))
    names.update(config.get("evaluate", {}).get("success_templates", []))

    tpl_dir = Path(config["templates_dir"])
    missing = sorted(n for n in names if not (tpl_dir / f"{n}.png").exists())
    if missing:
        sys.exit(
            f"missing {len(missing)} template(s) in {tpl_dir}/ - capture them first "
            f"(see {tpl_dir}/README.md):\n  " + "\n  ".join(f"{n}.png" for n in missing)
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Emulator reroll / auto-progress bot")
    parser.add_argument("--game", default="digimon_up", help="config name under config/")
    parser.add_argument("--serial", action="append",
                        help="ADB serial (repeatable); default: auto-discover")
    parser.add_argument("--max-iterations", type=int, default=0,
                        help="stop each device after N attempts (0 = until hit)")
    parser.add_argument("--list-devices", action="store_true")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
    )

    serials = args.serial or discover()
    if args.list_devices:
        print("\n".join(serials) if serials else "no devices found")
        return
    if not serials:
        sys.exit("no ADB devices found - is the emulator running with ADB enabled?")

    config = load_config(args.game)
    check_templates(config)
    log.info("game: %s | devices: %s", config["game"]["package"], ", ".join(serials))

    threads = []
    for serial in serials:
        bot = RerollBot(Device(serial), config)
        t = threading.Thread(target=bot.run, args=(args.max_iterations,),
                             name=serial, daemon=True)
        t.start()
        threads.append(t)
    try:
        for t in threads:
            t.join()
    except KeyboardInterrupt:
        log.info("interrupted - exiting (emulators keep their current state)")


if __name__ == "__main__":
    main()
