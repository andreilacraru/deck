"""Map normalised MPE voices onto GrandMA2 OSC fader messages.

This module is pure logic: given a :class:`~deck.events.Voice` and the user's
:class:`~deck.config.MappingConfig` / :class:`~deck.config.OscConfig`, it returns
a list of :class:`OscMessage` (address + value) tuples.  The actual sending is
done elsewhere, which keeps the mapping trivially unit-testable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from .config import MappingConfig, OscConfig
from .events import Voice


@dataclass
class OscMessage:
    address: str
    value: float


class Mapper:
    def __init__(self, mapping: MappingConfig, osc: OscConfig) -> None:
        self.mapping = mapping
        self.osc = osc

    # -- slot / executor resolution ----------------------------------------

    def slot_for_note(self, note: int) -> int:
        """Map a MIDI note number to a fixture slot index.

        Notes are taken relative to ``base_note`` and wrapped modulo
        ``num_fixtures`` so the controller's whole range stays useful even with
        only a handful of fixtures.
        """

        n = self.mapping.num_fixtures
        if n <= 0:
            return 0
        return (note - self.mapping.base_note) % n

    def _fader_address(self, exec_number: int) -> str:
        return self.osc.fader_template.format(
            prefix=self.osc.prefix,
            page=self.mapping.page,
            exec=exec_number,
        )

    def _scaled(self, normalised: float) -> float:
        """Scale a 0..1 value into the console's configured fader range."""

        return round(normalised * self.osc.fader_range, 4)

    # -- voice -> OSC -------------------------------------------------------

    def messages_for_voice(self, voice: Voice) -> List[OscMessage]:
        slot = self.slot_for_note(voice.note)
        messages: List[OscMessage] = []

        if self.mapping.intensity_from_pressure:
            messages.append(
                OscMessage(
                    self._fader_address(self.mapping.intensity_exec_base + slot),
                    self._scaled(voice.pressure),
                )
            )

        if self.mapping.color_from_slide:
            messages.append(
                OscMessage(
                    self._fader_address(self.mapping.color_exec_base + slot),
                    self._scaled(voice.slide),
                )
            )

        if self.mapping.effect_from_glide:
            # glide is -1..1 (centred); fold to 0..1 with neutral at 0.5.
            effect = (voice.glide + 1.0) / 2.0
            messages.append(
                OscMessage(
                    self._fader_address(self.mapping.effect_exec_base + slot),
                    self._scaled(effect),
                )
            )

        return messages

    def messages_for_release(self, voice: Voice) -> List[OscMessage]:
        """Messages to emit when a note is released."""

        if not (
            self.mapping.intensity_from_pressure
            and self.mapping.zero_intensity_on_release
        ):
            return []
        slot = self.slot_for_note(voice.note)
        return [
            OscMessage(
                self._fader_address(self.mapping.intensity_exec_base + slot),
                self._scaled(0.0),
            )
        ]
