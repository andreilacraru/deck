"""Wire the pieces together: MIDI in -> MPE decode -> map -> OSC out."""

from __future__ import annotations

import logging
import threading
from typing import List

from .config import Config
from .events import Voice
from .mapping import Mapper, OscMessage
from .mpe import MpeDecoder
from .osc_client import OscClient

log = logging.getLogger("deck.app")


class Bridge:
    """The running MPE-to-GrandMA2 bridge.

    The MIDI callback fires on rtmidi's thread, so the decode/map/send path is
    guarded by a lock.  Sending is just non-blocking UDP, so doing it inline is
    fine for the message rates an MPE controller produces.
    """

    def __init__(self, config: Config, osc: OscClient) -> None:
        self.config = config
        self.osc = osc
        self.mapper = Mapper(config.mapping, config.osc)
        self._lock = threading.Lock()
        self.decoder = MpeDecoder(
            master_channel=config.midi.master_channel,
            member_low=config.midi.member_low,
            member_high=config.midi.member_high,
            on_voice_start=self._on_voice_change,
            on_voice_update=self._on_voice_change,
            on_voice_end=self._on_voice_end,
        )

    # -- decoder callbacks --------------------------------------------------

    def _on_voice_change(self, voice: Voice) -> None:
        self._emit(self.mapper.messages_for_voice(voice))

    def _on_voice_end(self, voice: Voice) -> None:
        self._emit(self.mapper.messages_for_release(voice))

    def _emit(self, messages: List[OscMessage]) -> None:
        for msg in messages:
            self.osc.send(msg.address, msg.value)

    # -- entry point for incoming MIDI -------------------------------------

    def handle_midi(self, msg) -> None:
        with self._lock:
            self.decoder.handle_message(msg)
