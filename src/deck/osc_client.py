"""Thin OSC sender wrapper around python-osc, with a dry-run mode.

``python-osc`` is imported lazily so the rest of the app (and the test suite)
does not require it to be installed.  In ``dry_run`` mode nothing is sent over
the network; messages are printed instead, which is handy for development
without a console on the LAN.
"""

from __future__ import annotations

import logging
from typing import Optional

log = logging.getLogger("deck.osc")


class OscClient:
    def __init__(self, host: str, port: int, dry_run: bool = False) -> None:
        self.host = host
        self.port = port
        self.dry_run = dry_run
        self._client = None  # type: ignore[assignment]
        if not dry_run:
            from pythonosc.udp_client import SimpleUDPClient  # lazy

            self._client = SimpleUDPClient(host, port)

    def send(self, address: str, value) -> None:
        if self.dry_run or self._client is None:
            log.info("OSC %s:%d  %s  %s", self.host, self.port, address, value)
            return
        self._client.send_message(address, value)

    def close(self) -> None:  # symmetry / future-proofing
        self._client = None
