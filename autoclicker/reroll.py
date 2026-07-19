"""Reroll loop: fresh start -> summon -> evaluate results -> reset or stop.

DIGIMON UP specifics that shape this loop:
  - Reset is the in-game "Delete Account" (Menu > Other > Delete Account), so
    app data survives and assets never re-download. `pm clear` is only a
    fallback if the game wedges.
  - Success = one of `success_templates` (cropped from the summon result
    screen) appearing while we tap through the 10-pull result reveal.

On a hit the bot saves the winning screenshot to hits/, logs loudly, and
parks that device so you can bind the account by hand.
"""

from __future__ import annotations

import datetime
import logging
import time
from pathlib import Path
from typing import Any

import cv2

from .adb import Device
from .flow import FlowError, FlowRunner
from .vision import TemplateBank

log = logging.getLogger(__name__)


class RerollBot:
    def __init__(self, device: Device, config: dict[str, Any], hits_dir: str | Path = "hits"):
        self.device = device
        self.config = config
        self.package: str = config["game"]["package"]
        self.bank = TemplateBank(config["templates_dir"])
        self.runner = FlowRunner(device, self.bank, config)
        self.hits_dir = Path(hits_dir)

    def _evaluate_pull(self) -> bool:
        """Tap through the summon result reveal, checking each screen for a hit."""
        eval_cfg = self.config.get("evaluate", {})
        success = eval_cfg.get("success_templates", [])
        taps = int(eval_cfg.get("max_result_taps", 15))
        tap_point = eval_cfg.get("tap_point", [540, 1600])
        threshold = float(eval_cfg.get("threshold", self.runner.threshold))

        if not success:
            raise FlowError("config 'evaluate.success_templates' is empty - nothing to reroll for")

        for i in range(taps):
            screen = self.runner.screenshot()
            m = self.bank.find_any(screen, success, threshold)
            if m:
                self.hits_dir.mkdir(parents=True, exist_ok=True)
                stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
                out = self.hits_dir / f"{self.device.serial.replace(':', '_')}-{stamp}-{m.name}.png"
                cv2.imwrite(str(out), screen)
                log.warning("[%s] *** HIT: %s (score %.3f) -> %s ***",
                            self.device.serial, m.name, m.score, out)
                return True
            self.device.tap(*tap_point)
            time.sleep(1.5)
        return False

    def _reset(self) -> None:
        try:
            self.runner.run_flow("delete_account")
        except FlowError as e:
            log.warning("[%s] delete_account flow failed (%s); falling back to pm clear",
                        self.device.serial, e)
            self.device.force_stop(self.package)
            self.device.clear_app_data(self.package)
        self.device.force_stop(self.package)
        time.sleep(2)

    def run(self, max_iterations: int = 0) -> bool:
        """Reroll until a hit (returns True) or max_iterations is exhausted (0 = forever)."""
        iteration = 0
        while True:
            iteration += 1
            log.info("[%s] ----- reroll attempt #%d -----", self.device.serial, iteration)
            try:
                self.device.launch(self.package)
                self.runner.run_flow("fresh_start")
                self.runner.run_flow("summon")
                if self._evaluate_pull():
                    log.warning("[%s] parking device after %d attempts - go bind this account!",
                                self.device.serial, iteration)
                    return True
                self._reset()
            except FlowError as e:
                log.error("[%s] attempt #%d failed: %s - restarting app", self.device.serial,
                          iteration, e)
                self.device.force_stop(self.package)
                time.sleep(3)
            if max_iterations and iteration >= max_iterations:
                log.info("[%s] reached max iterations (%d), stopping", self.device.serial,
                         max_iterations)
                return False
