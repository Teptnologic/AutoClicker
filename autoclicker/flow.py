"""Config-driven flow engine.

A flow is an ordered list of steps. Each step polls the screen until one of its
`find` templates appears (or a timeout hits), then performs its action:

  - tap_match:  tap the center of the matched template
  - tap_point:  tap a fixed [x, y]
  - swipe:      swipe [x1, y1, x2, y2, ms]
  - wait:       do nothing (just wait for the template, e.g. a loading screen)

Step options:
  - timeout:     seconds to keep polling (default 60)
  - optional:    if true, a timeout skips the step instead of failing the run
  - post_delay:  seconds to sleep after acting (default 1.0)
  - until_gone:  if true, repeat the action every poll until the template
                 no longer matches (good for "tap to skip" screens)

Global `interrupts` (popup close buttons, "OK" dialogs, ads) are checked on
every poll and tapped away before the step's own templates are evaluated.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from .adb import Device
from .vision import Match, TemplateBank, decode_png

log = logging.getLogger(__name__)


class FlowError(RuntimeError):
    pass


class FlowRunner:
    def __init__(self, device: Device, bank: TemplateBank, config: dict[str, Any]):
        self.device = device
        self.bank = bank
        self.config = config
        self.threshold = float(config.get("threshold", 0.87))
        self.poll_interval = float(config.get("poll_interval", 1.5))
        self.interrupts: list[dict] = config.get("interrupts", [])

    def screenshot(self):
        return decode_png(self.device.screencap_png())

    def _handle_interrupts(self, screen) -> bool:
        """Tap away any known popup. Returns True if something was dismissed."""
        for intr in self.interrupts:
            m = self.bank.find(screen, intr["template"], self.threshold)
            if m:
                log.info("[%s] dismissing interrupt: %s", self.device.serial, m.name)
                self.device.tap(m.x, m.y)
                time.sleep(1.0)
                return True
        return False

    def wait_for(
        self, names: list[str], timeout: float, check_interrupts: bool = True
    ) -> Match | None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            screen = self.screenshot()
            if check_interrupts and self._handle_interrupts(screen):
                continue
            m = self.bank.find_any(screen, names, self.threshold)
            if m:
                return m
            time.sleep(self.poll_interval)
        return None

    def run_step(self, step: dict[str, Any]) -> None:
        name = step.get("name", "?")
        action = step.get("action", "tap_match")
        finds: list[str] = step.get("find", [])
        timeout = float(step.get("timeout", 60))
        post_delay = float(step.get("post_delay", 1.0))
        serial = self.device.serial

        match: Match | None = None
        if finds:
            match = self.wait_for(finds, timeout)
            if match is None:
                if step.get("optional"):
                    log.info("[%s] step '%s': not found, skipping (optional)", serial, name)
                    return
                raise FlowError(f"step '{name}': none of {finds} appeared within {timeout}s")

        log.info("[%s] step '%s': %s%s", serial, name, action,
                 f" on {match.name}@({match.x},{match.y})" if match else "")

        def act() -> None:
            if action == "tap_match":
                assert match is not None, f"step '{name}': tap_match requires 'find'"
                self.device.tap(match.x, match.y)
            elif action == "tap_point":
                x, y = step["point"]
                self.device.tap(x, y)
            elif action == "swipe":
                x1, y1, x2, y2, ms = step["swipe"]
                self.device.swipe(x1, y1, x2, y2, ms)
            elif action == "wait":
                pass
            else:
                raise FlowError(f"step '{name}': unknown action '{action}'")

        act()
        time.sleep(post_delay)

        if step.get("until_gone") and finds:
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                screen = self.screenshot()
                m = self.bank.find_any(screen, finds, self.threshold)
                if m is None:
                    return
                self.device.tap(m.x, m.y)
                time.sleep(post_delay)
            raise FlowError(f"step '{name}': template still present after {timeout}s")

    def run_flow(self, flow_name: str) -> None:
        steps = self.config.get("flows", {}).get(flow_name)
        if not steps:
            raise FlowError(f"flow '{flow_name}' not defined in config")
        log.info("[%s] === flow '%s' (%d steps) ===", self.device.serial, flow_name, len(steps))
        for step in steps:
            self.run_step(step)
