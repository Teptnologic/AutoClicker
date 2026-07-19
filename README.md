# AutoClicker

ADB + OpenCV automation for Android emulators on Windows: auto-progress bots
and reroll loops. First target: **DIGIMON UP** (`com.bandainamcoent.dgup_ww`)
reroll — tutorial → Special Summon 10-pull → check for the featured Digimon →
in-game Delete Account → repeat, in parallel across emulator instances.

> Automation and multi-instancing generally violate game ToS. Reroll on
> throwaway accounts and understand the ban risk before pointing this at an
> account you care about.

## Setup (Windows)

1. Install **MuMu Player 12** or **LDPlayer 9** and enable ADB in the emulator
   settings. Set the instance resolution to **1080x1920 (portrait), 240 DPI**.
2. Install [platform-tools](https://developer.android.com/tools/releases/platform-tools)
   and make sure `adb` is on your PATH.
3. `pip install -r requirements.txt` (Python 3.10+).
4. Install DIGIMON UP inside each emulator instance from Google Play.
5. Capture the template images — see `templates/digimon_up/README.md`.
   The bot cannot run until these exist; they must come from your emulator at
   the resolution above.

## Run

```
python main.py --list-devices                    # verify emulators are visible
python main.py --game digimon_up                 # reroll on every instance
python main.py --game digimon_up --serial 127.0.0.1:5555
```

Multi-instance: clone the instance in MuMu/LDPlayer's multi-instance manager
and start them all; `main.py` auto-connects to the well-known ADB ports and
runs one reroll thread per device. On a hit, the winning screenshot lands in
`hits/` and that instance parks itself so you can bind the account manually.

## Layout

```
autoclicker/adb.py      ADB discovery + per-device commands (tap, screencap, ...)
autoclicker/vision.py   template matching (OpenCV)
autoclicker/flow.py     config-driven step engine (find template -> act)
autoclicker/reroll.py   reroll loop: fresh_start -> summon -> evaluate -> reset
config/digimon_up.yaml  the DIGIMON UP reroll route
templates/digimon_up/   your cropped template PNGs (see its README)
main.py                 CLI
```

Adding another game = a new `config/<game>.yaml` + a `templates/<game>/`
folder; no code changes needed unless the game requires new action types.
